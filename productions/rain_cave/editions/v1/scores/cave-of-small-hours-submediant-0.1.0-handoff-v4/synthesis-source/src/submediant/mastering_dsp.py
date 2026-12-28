"""Bounded post-mix EQ, linked dynamics, oversampled limiting and final conversion."""
from dataclasses import dataclass
from pathlib import Path
import math
import struct
import subprocess
import numpy as np
from scipy.signal import resample_poly
from .component_model import require,identity
from .production_model import BusLayout
from .production_audio import open_audio
from .master_meter import MasterInputMeter
from .mastering_model import MasteringSettings


@dataclass(frozen=True)
class MasteringOptions:
    oversample_rate: int=192000
    block_frames: int=4096
    def __post_init__(self):
        require(self.oversample_rate==192000,'Only the qualified192kHz limiter clock is supported')
        require(type(self.block_frames) is int and 1<=self.block_frames<=65536,'Invalid mastering block size')


def independent_true_peak(samples):
    """Eight-times Kaiser-polyphase reference, with bounded overlap windows.

    Independent of FFmpeg's resampler/scanner; maximum linear amplitude, including
    between samples. Qualifies the current source/delivery bands, not all codecs.
    """
    peak=0.;frames=len(samples)
    for start in range(0,frames,4096):
        end=min(frames,start+4096);left=max(0,start-64);right=min(frames,end+64)
        reconstructed=resample_poly(samples[left:right],8,1,axis=0,window=('kaiser',10.))
        middle=reconstructed[(start-left)*8:(end-left)*8]
        peak=max(peak,float(np.max(np.abs(middle),initial=0)))
    return peak


def _header(stream,frames,rate,layout,bits):
    channels=len(layout.channels);width=bits//8;size=frames*channels*width
    require(size+60<2**32,'WAV exceeds RIFF size budget')
    stream.write(b'RIFF'+struct.pack('<I',60+size)+b'WAVEfmt '+struct.pack('<I',40))
    stream.write(struct.pack('<HHIIHHHHI16s',0xfffe,channels,rate,rate*channels*width,channels*width,bits,22,bits,
        4 if layout is BusLayout.MONO else 3,bytes.fromhex('0100000000001000800000aa00389b71')))
    stream.write(b'data'+struct.pack('<I',size))


def write_pcm24(path,samples,rate,layout,seed):
    """Final-only TPDF: two independent U[0,1) draws, difference in integer LSBs."""
    rng=np.random.Generator(np.random.PCG64(seed));clipped=0;scale=2**23
    with Path(path).open('wb') as stream:
        _header(stream,len(samples),rate,layout,24)
        for start in range(0,len(samples),4096):
            block=samples[start:start+4096];require(np.isfinite(block).all(),'Nonfinite quantizer input')
            draws=rng.random((*block.shape,2));noise=draws[...,0]-draws[...,1]
            rounded=np.rint(block*scale+noise)
            clipped+=int(np.count_nonzero((rounded < -scale)|(rounded > scale-1)))
            integer=np.clip(rounded,-scale,scale-1).astype(np.int32)
            packed=np.stack((integer&255,(integer>>8)&255,(integer>>16)&255),axis=-1).astype('u1')
            stream.write(packed.tobytes())
    return dict(bits=24,encoding='PCM signed little-endian WAVEFORMATEXTENSIBLE',seed=seed,
        generator='NumPy PCG64',rounding='ties-to-even',scale=scale,clippedSamples=clipped,
        dither='TPDF non-subtractive, difference of two U[0,1), +/-1 LSB support (2 LSB peak-to-peak), applied once after SRC')


def _listening(path,samples,rate,layout,gain):
    with Path(path).open('wb') as stream:
        _header(stream,len(samples),rate,layout,16)
        for start in range(0,len(samples),4096):
            block=samples[start:start+4096]*gain
            require(np.max(np.abs(block),initial=0)<1,'Listening comparison would clip')
            stream.write(np.rint(block*32768).astype('<i2').tobytes())


def reduction_observation(before,after,rate):
    """Sample-aligned shared-scalar gain estimate; silence is explicitly unavailable."""
    require(before.shape==after.shape,'Gain-reduction stages are not aligned')
    traces=[];total=0.;count=0;maximum=None;residual=0.
    step=max(1,rate//10)
    for start in range(0,len(before),step):
        x=before[start:start+step];y=after[start:start+step]
        indices=np.argmax(np.abs(x),axis=1);rows=np.arange(len(x));v=x[rows,indices];valid=np.abs(v)>1e-12
        if np.any(valid):
            gain=y[rows[valid],indices[valid]]/v[valid]
            require(np.all((gain>0)&(gain<=1+1e-9)),'Processor is not the declared attenuating shared gain')
            error=float(np.max(np.abs(y[valid]-x[valid]*gain[:,None])))
            residual=max(residual,error);require(error<1e-9,'Unlinked stereo gain detected')
            db=np.maximum(0,-20*np.log10(gain));highest=float(np.max(db))
            maximum=highest if maximum is None else max(maximum,highest)
            total+=float(np.sum(db));count+=len(db)
            traces.append(dict(startFrame=start,maximumReductionDb=highest,meanReductionDb=float(np.mean(db))))
        else:traces.append(dict(startFrame=start,maximumReductionDb=None,meanReductionDb=None))
    return dict(method='Sample-aligned max-input-channel y/x estimate of shared scalar; |x|<=1e-12 unobservable',
        sampleRate=rate,maximumReductionDb=maximum,meanReductionDb=total/count if count else None,
        observedFrames=count,maximumInterchannelResidual=residual,trace10Hz=traces)


class MasteringEngine:
    implementation_id='submediant.ffmpeg-linked-mastering-v1'
    def __init__(self,meter: MasterInputMeter,options: MasteringOptions):self.meter,self.options=meter,options
    def preflight(self,layout):
        require(layout in (BusLayout.MONO,BusLayout.STEREO),'Mastering5.1 requires qualified LFE/link-group policy; no implicit downmix')
        info=self.meter.preflight()
        for name in ('bass','treble','acompressor','alimiter','aresample'):
            p=subprocess.run([self.meter.executable,'-hide_banner','-h','filter='+name],capture_output=True,text=True,check=True,timeout=15)
            require('Filter '+name in p.stdout,'Missing mastering filter: '+name)
        return dict(implementation=self.implementation_id,tool=info,oversampleRate=self.options.oversample_rate,
            resampler='SWR filter_size64 phase_shift10 linear_interp0 exact_rational1 cutoff0.97 filter_typekaiser kaiser_beta9 dither_methodnone',
            compressor='maximum-channel linked peak detector, downward, level_in1 makeup1 mix1',
            limiter='FFmpeg lookahead maximum-channel sample limiter at192kHz; level0 asc0 latency1; final output independently checked')
    def _run(self,source,target,rate,layout,filters):
        args=[self.meter.executable,'-v','error','-y','-nostdin','-threads','1','-filter_threads','1',
            '-f','f64le','-ar',str(rate),'-ac',str(len(layout.channels)),'-channel_layout',layout.ffmpeg,'-i',str(source),
            '-af',filters or 'anull','-c:a','pcm_f64le','-f','f64le',str(target)]
        subprocess.run(args,capture_output=True,check=True,timeout=180)
    def _resample(self,rate):
        return f'aresample={rate}:resampler=swr:filter_size=64:phase_shift=10:linear_interp=0:exact_rational=1:cutoff=0.97:filter_type=kaiser:kaiser_beta=9:dither_method=none'
    def _raw(self,path,samples,padding=0):
        with Path(path).open('wb') as stream:
            for start in range(0,len(samples),self.options.block_frames):
                block=samples[start:start+self.options.block_frames];require(np.isfinite(block).all(),'Nonfinite mastering input')
                stream.write(block.astype('<f8').tobytes())
            while padding:
                count=min(padding,self.options.block_frames);stream.write(np.zeros((count,samples.shape[1]),dtype='<f8').tobytes());padding-=count
    def _array(self,path,channels,expected=None):
        size=Path(path).stat().st_size;require(size%(channels*8)==0,'Invalid float stream size')
        frames=size//(channels*8)
        require(0<frames<=192000*246,'Float stream exceeds duration budget')
        if expected is not None:require(frames==expected,'Mastering latency/EOF frame count mismatch')
        return np.memmap(path,mode='r',dtype='<f8',shape=(frames,channels))
    def _npy(self,raw,path,channels,expected=None):
        samples=self._array(raw,channels,expected)
        out=np.lib.format.open_memmap(path,mode='w+',dtype='<f8',shape=samples.shape)
        for start in range(0,len(samples),self.options.block_frames):
            block=samples[start:start+self.options.block_frames];require(np.isfinite(block).all(),'Nonfinite processor output');out[start:start+len(block)]=block
        out.flush();del out;return path
    def _measure(self,path,frames,rate,layout,stage):
        report=self.meter.measure(path,frames,layout,rate)
        return {**report,'scope':'Post-mix mastering observation; no measurement-induced gain change','stage':stage}
    def _peak_check(self,samples,measurement,ceiling):
        peak=independent_true_peak(samples);allowed=10**(ceiling/20)
        require(peak<=allowed,'Independent reconstructed true peak exceeds ceiling')
        reported=measurement['truePeakDbtp']
        require(reported is None or reported<=ceiling-.1,'Reported true peak lacks precision-safe ceiling margin')
        return dict(linear=peak,dbtp=20*math.log10(peak) if peak else None,method='Independent SciPy8x Kaiser10 polyphase reference',ceilingDbtp=ceiling)
    def render(self,source,frames,rate,layout,settings: MasteringSettings,directory,*,observations=None):
        from .output_paths import check_output_paths
        directory=Path(directory)
        names=('input.raw','input.npy','eq.raw','eq.npy','compressed.raw','compressed.npy','gain.raw','gain.npy',
            'pre-limit.raw','limited.raw','master.raw','reference.raw','master.npy','reference.npy','master-24bit.wav',
            'decoded.raw','decoded.npy','reference-listening.wav','master-listening.wav',
            'reference-listening.raw','reference-listening.npy','master-listening.raw','master-listening.npy')
        check_output_paths((source,),tuple(directory/name for name in names))
        backend=self.preflight(layout);channels=len(layout.channels)
        require(rate in (24000,48000) and type(rate) is int and 0<frames<=rate*244,'Unsupported mastering source')
        require(isinstance(settings,MasteringSettings),'Expected mastering settings')
        eq=settings.eq;compressor=settings.compressor;limiter=settings.limiter
        eq_active=eq.enabled and bool(eq.low_db or eq.high_db)
        if eq_active:require(settings.tail_seconds>=.5,'Active shelving EQ needs500ms tail budget')
        if limiter.enabled or settings.output_rate!=rate:require(settings.tail_seconds>=.1,'Rate conversion/limiting needs explicit tail padding')
        samples=open_audio(source,frames,channels);padding=round(settings.tail_seconds*rate);input_frames=frames+padding
        output_frames=(input_frames*settings.output_rate+rate-1)//rate
        raw=directory/'input.raw';self._raw(raw,samples,padding)
        input_path=self._npy(raw,directory/'input.npy',channels,input_frames)
        if observations is not None:observations.capture('input',open_audio(input_path,input_frames,channels),rate)
        measurements={'input':self._measure(input_path,input_frames,rate,layout,'input')}
        filters=[]
        if eq_active:
            for name,hz,db in (('bass',eq.low_hz,eq.low_db),('treble',eq.high_hz,eq.high_db)):
                if db:filters.append(f'{name}=f={hz}:g={db}:t=q:w=0.7071067811865476:r=f64:normalize=0')
        eq_raw=directory/'eq.raw';self._run(raw,eq_raw,rate,layout,','.join(filters))
        eq_path=self._npy(eq_raw,directory/'eq.npy',channels,input_frames)
        if observations is not None:observations.capture('eq',open_audio(eq_path,input_frames,channels),rate)
        measurements['after_eq']=self._measure(eq_path,input_frames,rate,layout,'after_eq')
        comp_filter=''
        if compressor.enabled:
            c=compressor
            comp_filter=f'acompressor=level_in=1:mode=downward:threshold={10**(c.threshold_db/20)}:ratio={c.ratio}:attack={c.attack_ms}:release={c.release_ms}:makeup=1:knee={c.knee}:link=maximum:detection=peak:mix=1'
        comp_raw=directory/'compressed.raw';self._run(eq_raw,comp_raw,rate,layout,comp_filter)
        comp_path=self._npy(comp_raw,directory/'compressed.npy',channels,input_frames)
        if observations is not None:observations.capture('compression',open_audio(comp_path,input_frames,channels),rate)
        compression=reduction_observation(open_audio(eq_path,input_frames,channels),open_audio(comp_path,input_frames,channels),rate)
        measurements['after_compression']=self._measure(comp_path,input_frames,rate,layout,'after_compression')
        integrated=measurements['after_compression']['integratedLufs']
        gain_db=max(-24,min(24,settings.target_lufs-integrated)) if settings.target_lufs is not None and integrated is not None else 0.
        gain=10**(gain_db/20);comp=open_audio(comp_path,input_frames,channels)
        gain_path=directory/'gain.npy';out=np.lib.format.open_memmap(gain_path,mode='w+',dtype='<f8',shape=comp.shape)
        for start in range(0,input_frames,self.options.block_frames):out[start:start+self.options.block_frames]=comp[start:start+self.options.block_frames]*gain
        out.flush();del out
        if observations is not None:observations.capture('gain',open_audio(gain_path,input_frames,channels),rate)
        measurements['after_gain']=self._measure(gain_path,input_frames,rate,layout,'after_constant_gain')
        gain_raw=directory/'gain.raw';self._raw(gain_raw,open_audio(gain_path,input_frames,channels))
        master_raw=directory/'master.raw';reference_raw=directory/'reference.raw'
        limiter_observation={'bypassed':True,'maximumReductionDb':0}
        if limiter.enabled:
            up=self.options.oversample_rate;up_frames=input_frames*up//rate
            pre=directory/'pre-limit.raw';limited=directory/'limited.raw'
            self._run(gain_raw,pre,rate,layout,self._resample(up))
            effective=limiter.ceiling_dbtp-limiter.safety_margin_db
            self._run(pre,limited,up,layout,f'alimiter=level_in=1:level_out=1:limit={10**(effective/20)}:attack={limiter.attack_ms}:release={limiter.release_ms}:asc=0:level=0:latency=1')
            limiter_observation=reduction_observation(self._array(pre,channels,up_frames),self._array(limited,channels,up_frames),up)
            limiter_observation.update(internalCeilingDbfs=effective,lookaheadCompensated=True)
            if observations is not None:observations.capture('limiter',self._array(limited,channels,up_frames),up)
            self._run(limited,master_raw,up,layout,self._resample(settings.output_rate))
            self._run(raw,reference_raw,rate,layout,self._resample(up)+','+self._resample(settings.output_rate))
            pre.unlink();limited.unlink()
        else:
            if observations is not None:observations.capture('limiter',open_audio(gain_path,input_frames,channels),rate)
            conversion=self._resample(settings.output_rate) if settings.output_rate!=rate else ''
            self._run(gain_raw,master_raw,rate,layout,conversion);self._run(raw,reference_raw,rate,layout,conversion)
        master_path=self._npy(master_raw,directory/'master.npy',channels,output_frames)
        reference_path=self._npy(reference_raw,directory/'reference.npy',channels,output_frames)
        master=open_audio(master_path,output_frames,channels);reference=open_audio(reference_path,output_frames,channels)
        if settings.tail_seconds>=.1:
            require(np.max(np.abs(master[-max(1,settings.output_rate//50):]),initial=0)<1e-9,'Mastering response exceeds declared tail padding')
        measurements['master_float']=self._measure(master_path,output_frames,settings.output_rate,layout,'master_float')
        reference_measure=self._measure(reference_path,output_frames,settings.output_rate,layout,'unprocessed_rate_matched_reference')
        float_peak=self._peak_check(master,measurements['master_float'],limiter.ceiling_dbtp)
        delivery=directory/'master-24bit.wav';quantization=write_pcm24(delivery,master,settings.output_rate,layout,settings.dither_seed)
        require(quantization['clippedSamples']==0,'Final quantization clipped')
        decoded_raw=directory/'decoded.raw'
        subprocess.run([self.meter.executable,'-v','error','-y','-nostdin','-i',str(delivery),'-map','0:a:0','-c:a','pcm_f64le','-f','f64le',str(decoded_raw)],capture_output=True,check=True,timeout=120)
        decoded_path=self._npy(decoded_raw,directory/'decoded.npy',channels,output_frames)
        if observations is not None:observations.capture('delivery',open_audio(decoded_path,output_frames,channels),settings.output_rate)
        measurements['delivered_pcm24']=self._measure(decoded_path,output_frames,settings.output_rate,layout,'decoded_pcm24')
        delivery_peak=self._peak_check(open_audio(decoded_path,output_frames,channels),measurements['delivered_pcm24'],limiter.ceiling_dbtp)
        achieved=measurements['delivered_pcm24']['integratedLufs']
        error=achieved-settings.target_lufs if achieved is not None and settings.target_lufs is not None else None
        if settings.strict_target and settings.target_lufs is not None:require(error is not None and abs(error)<=settings.target_tolerance_lu,'Strict loudness goal not achieved')
        arrays={'reference':reference,'master':master}
        base_measures={'reference':reference_measure,'master':measurements['master_float']}
        safe_gains={}
        for label,array in arrays.items():
            peak=max(max(base_measures[label]['samplePeak']),independent_true_peak(array))
            safe_gains[label]=.95/peak if peak else 1.
        reliable=all(m['integratedLufs'] is not None for m in base_measures.values())
        if reliable:
            common_goal=min(-24.,*(base_measures[label]['integratedLufs']+20*math.log10(safe_gains[label]) for label in arrays))
            gains={label:min(safe_gains[label],10**((common_goal-base_measures[label]['integratedLufs'])/20)) for label in arrays}
            method='Common feasible whole-track integrated LUFS'
        else:
            rms={label:float(np.sqrt(np.mean(np.square(m['rms'])))) for label,m in base_measures.items()}
            common_goal=min(.08,*(rms[label]*safe_gains[label] for label in arrays))
            gains={label:min(safe_gains[label],common_goal/rms[label]) if rms[label] else 1. for label in arrays}
            method='Common RMS fallback; integrated loudness unavailable'
        listening={};comparison_status='unavailable'
        for attempt in range(3):
            for label,array in arrays.items():
                wav=directory/(label+'-listening.wav');_listening(wav,array,settings.output_rate,layout,gains[label])
                raw_audition=directory/(label+'-listening.raw')
                subprocess.run([self.meter.executable,'-v','error','-y','-nostdin','-i',str(wav),'-map','0:a:0','-c:a','pcm_f64le','-f','f64le',str(raw_audition)],capture_output=True,check=True,timeout=120)
                audition=self._npy(raw_audition,directory/(label+'-listening.npy'),channels,output_frames)
                measured=self._measure(audition,output_frames,settings.output_rate,layout,label+'_listening_pcm16')
                listening[label]=dict(gain=gains[label],sourceLufs=base_measures[label]['integratedLufs'],
                    achievedLufs=measured['integratedLufs'],rms=measured['rms'],measurements=measured,
                    policy=method+'; independent reconstructed-peak safe; PCM16 audition without dither')
            comparison_levels=[listening[label]['achievedLufs'] for label in arrays]
            if reliable and all(v is not None for v in comparison_levels):
                if abs(comparison_levels[0]-comparison_levels[1])<=.2:
                    comparison_status='loudness-matched';break
                # Only comparison gain changes; always use original float arrays.
                common_goal=min(common_goal,*comparison_levels)-.1
                for label,value in zip(arrays,comparison_levels):gains[label]*=10**((common_goal-value)/20)
            else:
                comparison_status='unavailable after PCM16 quantization/gating' if reliable else 'RMS fallback; loudness matching unavailable';break
        require(not reliable or comparison_status in ('loudness-matched','unavailable after PCM16 quantization/gating'),
            'Listening loudness matching failed within safe peak/gain budget')
        comparison=dict(method=method,commonTarget=common_goal,commonTargetUnit='LUFS' if reliable else 'linear RMS',status=comparison_status,
            loudnessToleranceLu=.2,comparisonPasses=attempt+1)
        return dict(format='submediant.mastering-report',version=1,backend=backend,backendId=identity(backend),
            inputRate=rate,inputFrames=frames,tailPaddingInputFrames=padding,outputRate=settings.output_rate,outputFrames=output_frames,
            layout=layout.value,channels=list(layout.channels),originFrame=0,addedSchedulingLatencyFrames=0,
            timing='Limiter lookahead and SRC compensated; source acoustic/algorithmic timing preserved, tail padding appended',
            sourceBandwidth='Rate-converted retained source; no new source bandwidth or native48k synthesis claimed',
            eqBypassed=not eq_active,compression=compression,limiter=limiter_observation,constantGainDb=gain_db,
            loudnessGoal=dict(targetLufs=settings.target_lufs,achievedLufs=achieved,errorLu=error,strict=settings.strict_target,toleranceLu=settings.target_tolerance_lu),
            measurements=measurements,referenceMeasurement=reference_measure,independentFloatPeak=float_peak,independentDeliveryPeak=delivery_peak,
            quantization=quantization,listening=listening,comparison=comparison,artisticAcceptance='Not evaluated; human level-matched audition required')
