"""GPU-side convergence and selective ray compatibility, kept out of production."""
from pathlib import Path
from shader_options import entry_arguments


def extend(source,args):
    source=source.replace('float opticalNodeCount,opticalDebug,opticalSample,opticalLabelBase,opticalLabelCount;',
                          'float opticalNodeCount,opticalDebug,opticalSample,opticalLabelBase,opticalLabelCount;')
    # Independent transport samples; existing maximum remains two.
    source=source.replace('struct Shade {','struct Shade {\nfloat opticalPaths;',1)
    source=source.replace('for(int sampleIndex=0;sampleIndex<2;sampleIndex++){','for(int sampleIndex=0;sampleIndex<2;sampleIndex++){\n if(sampleIndex>=int(opticalPaths))break;')
    source=source.replace('return total/2.;','return total/max(1.,opticalPaths);')
    source=source.replace(' Shade a;',' Shade a;a.opticalPaths=max(1.,s.size.z);',2)
    if args.fast_rays:
        source=source.replace('primitive_acceleration_structure acceleration;','primitive_acceleration_structure acceleration;\ndevice const uint *ambiguity;uint lastPrimitive;float2 lastBary;',1)
        source=source.replace('float base=float(hit.primitive_id)*7.;','lastPrimitive=hit.primitive_id;lastBary=hit.triangle_barycentric_coord;\n float base=float(hit.primitive_id)*7.;',1)
        marker=' // Hardware locates the narrow candidate interval;'
        source=source.replace(marker,''' float edge=min(lastBary.x,min(lastBary.y,1.-lastBary.x-lastBary.y));
 if(ambiguity[lastPrimitive]==0&&edge>.001&&abs(dot(rd,geometric))>.025&&distance<20.)return true;
'''+marker,1)
        source=entry_arguments(source,'device const uint *ambiguity [[buffer(9)]]','a.ambiguity=ambiguity;')
        source=source.replace('constant float4 *metadata [[buffer(2)]],primitive_acceleration_structure', 'constant float4 *metadata [[buffer(2)]],device const uint *ambiguity [[buffer(9)]],primitive_acceleration_structure')
        source=source.replace('Shade a;a.acceleration=acceleration;a.opticalNodes', 'Shade a;a.ambiguity=ambiguity;a.acceleration=acceleration;a.opticalNodes')
    source+=(Path(__file__).parent/'pipeline.metal').read_text()
    return source
