"""Component contracts shared by equipment, panel composition and observation."""
from dataclasses import dataclass, field, fields, is_dataclass
from enum import Enum
from hashlib import sha256
import json
import math
import re
from types import MappingProxyType
from .panel_arrangement import PanelContainer
from .ranged_values import RangedNumber,IntegerRange,FixedRange

RATE=24000
MAX_FRAMES=RATE*240  # Authored score duration.
MAX_BASE_TAIL_FRAMES=RATE*4
MAX_RENDER_TAIL_FRAMES=2*MAX_BASE_TAIL_FRAMES
MAX_RENDER_FRAMES=MAX_FRAMES+MAX_RENDER_TAIL_FRAMES


def require(condition,message):
    if not condition: raise ValueError(message)


def identifier(value):
    require(isinstance(value,str) and re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}',value) is not None,'Invalid identifier')
    return value


def text(value):
    require(isinstance(value,str) and 0<len(value.strip())<=160,'Invalid display text')
    return value


def integer(value,lo,hi,label):
    require(type(value) is int and lo<=value<=hi,f'Invalid {label}')
    return value


def number(value,lo,hi,label):
    require(type(value) in (int,float) and math.isfinite(value) and lo<=value<=hi,f'Invalid {label}')
    return value


def record(data,required,optional=()):
    require(isinstance(data,dict) and set(required)<=set(data) and set(data)<=set(required)|set(optional),'Invalid document fields')


def typed_tuple(owner,name,kind):
    values=getattr(owner,name)
    require(isinstance(values,(tuple,list)) and all(isinstance(v,kind) for v in values),f'Expected typed {name}')
    object.__setattr__(owner,name,tuple(values))


def canonical(value):
    if is_dataclass(value): return {'type':type(value).__name__,**{f.name:canonical(getattr(value,f.name)) for f in fields(value) if f.name!='source_path' and f.metadata.get('identity',True) and not (f.metadata.get('identity_omit_none') and getattr(value,f.name) is None)}}
    if isinstance(value,Enum): return value.value
    if isinstance(value,(tuple,list)): return [canonical(v) for v in value]
    if isinstance(value,(dict,MappingProxyType)): return {k:canonical(v) for k,v in value.items()}
    return value


def identity(value):
    return sha256(json.dumps(canonical(value),sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


class InstrumentFamily(Enum):
    """Semantic musical input family used to validate a score part against its instrument."""
    STRING='string'
    PERCUSSION='percussion'


class PortKind(Enum):
    MUSICAL='musical'
    PERFORMANCE='performance'
    AUDIO='audio'
    ACOUSTIC='acoustic'


class Direction(Enum):
    INPUT='in'
    OUTPUT='out'


@dataclass(frozen=True)
class Port:
    id: str
    kind: PortKind
    direction: Direction
    summing: bool=False
    required: bool=True

    def __post_init__(self):
        identifier(self.id)
        require(isinstance(self.kind,PortKind) and isinstance(self.direction,Direction),'Expected typed port contract')
        require(type(self.required) is bool,'Invalid required-port declaration')
        require(type(self.summing) is bool and (not self.summing or self.direction is Direction.INPUT and self.kind is PortKind.AUDIO),'Invalid summing port')


@dataclass(frozen=True)
class SignalRef:
    """Identify one observed port by its root-to-child component path.

    ``path`` is an immutable tuple of 1–8 component IDs; ``port`` is the exposed
    signal name at that component. Equipment results use these objects as
    signal-map keys, independently of presentation labels.
    """
    path: tuple[str,...]
    port: str

    def __post_init__(self):
        require(isinstance(self.path,(tuple,list)) and 1<=len(self.path)<=8,'Invalid component path')
        object.__setattr__(self,'path',tuple(identifier(v) for v in self.path))
        identifier(self.port)


class DisplayKind(Enum):
    WAVEFORM='waveform'
    METER='meter'
    LED_STRIP='led-strip'
    STEREO_LEVEL='stereo-level'
    PIANO_KEYS='piano-keys'
    SETTING='setting'


class DisplayOrientation(Enum):
    """Horizontal or vertical direction of a component display readout."""
    HORIZONTAL='horizontal'
    VERTICAL='vertical'


class NumericControlKind(Enum):
    READOUT='readout'
    KNOB='knob'
    SLIDER='slider'


@dataclass(frozen=True)
class NumericDisplay:
    value: RangedNumber
    control: NumericControlKind=NumericControlKind.READOUT

    def __post_init__(self):
        require(isinstance(self.value,RangedNumber),'Numeric settings require a ranged value, not a primitive')
        require(isinstance(self.control,NumericControlKind),'Expected typed numeric control')

    @property
    def text(self): return self.value.text
    @property
    def unit(self): return self.value.spec.unit
    @property
    def position(self): return float(self.value.position)


@dataclass(frozen=True)
class NumericParameter:
    range: IntegerRange | FixedRange
    control: NumericControlKind

    def __post_init__(self):
        require(isinstance(self.range,(IntegerRange,FixedRange)),'Expected a ranged parameter specification')
        require(self.control in (NumericControlKind.KNOB,NumericControlKind.SLIDER),'Parameter needs a bounded control kind')

    def bind(self,value,label='parameter'):
        try: return self.range.from_dsp(value)
        except ValueError as exc: raise ValueError(f'{label}: {exc}') from exc
    def validate(self,value,label): return self.bind(value,label)
    def display(self,value): return NumericDisplay(self.bind(value),self.control)


class ChildLayout(Enum):
    FLOW='flow'
    COLUMN='column'
    GRID='grid'


class Presentation(Enum):
    STANDARD='standard'
    COMPACT='compact'
    TINY='tiny'


@dataclass(frozen=True)
class DisplayElement:
    id: str
    label: str
    kind: DisplayKind
    signal: SignalRef | None=None
    value: str | None=None
    numeric: NumericDisplay | None=None
    orientation: DisplayOrientation=field(default=DisplayOrientation.HORIZONTAL,metadata={"identity":False})

    def __post_init__(self):
        identifier(self.id);text(self.label)
        require(isinstance(self.orientation,DisplayOrientation) and (self.orientation is DisplayOrientation.HORIZONTAL or self.kind in (DisplayKind.LED_STRIP,DisplayKind.STEREO_LEVEL)),'Invalid display orientation')
        require(isinstance(self.kind,DisplayKind),'Expected typed display kind')
        if self.kind is DisplayKind.SETTING:
            require(self.signal is None and isinstance(self.value,str) and len(self.value)<=160,'Invalid setting display')
        elif self.kind is DisplayKind.PIANO_KEYS:
            require(isinstance(self,PianoKeysDisplay) and self.signal is None and self.value is None,
                    'Piano keys display reads the performed note events')
        else: require(isinstance(self.signal,SignalRef) and self.value is None,'Display needs an actual signal reference')
        require(self.numeric is None or isinstance(self.numeric,NumericDisplay) and self.kind is DisplayKind.SETTING and self.value==self.numeric.text,'Numeric display disagrees with declared setting')
        require(self.kind is not DisplayKind.STEREO_LEVEL or isinstance(self,StereoLevelDisplay),'Stereo levels require two typed signal references')

    @property
    def signal_refs(self):
        """Actual observation references, in display order (empty for settings)."""
        return (self.signal,) if self.signal is not None else ()


@dataclass(frozen=True)
class PianoKeysDisplay(DisplayElement):
    """An 88-column note-event display with up to two rows of lookahead."""
    kind: DisplayKind=field(default=DisplayKind.PIANO_KEYS,init=False)
    rows: int=field(default=3,kw_only=True)

    def __post_init__(self):
        super().__post_init__()
        integer(self.rows,1,3,'piano display rows')


@dataclass(frozen=True)
class StereoLevelDisplay(DisplayElement):
    """A mono-width split L/R level meter observing two distinct real signals.

    ``signal`` is left; ``right_signal`` is right. Both share the same fixed
    dBFS scale and time window. Only vertical orientation is currently supported.
    Existing single-signal DisplayElement representations remain unchanged.
    """
    right_signal: SignalRef=field(kw_only=True)
    kind: DisplayKind=field(default=DisplayKind.STEREO_LEVEL,init=False)
    orientation: DisplayOrientation=field(default=DisplayOrientation.VERTICAL,metadata={'identity':False})

    def __post_init__(self):
        super().__post_init__()
        require(isinstance(self.right_signal,SignalRef) and self.right_signal!=self.signal,'Stereo levels need distinct typed L/R references')
        require(self.orientation is DisplayOrientation.VERTICAL,'Stereo level orientation must be vertical')

    @property
    def signal_refs(self):return (self.signal,self.right_signal)


@dataclass(frozen=True)
class ComponentPanel:
    title: str
    elements: tuple[DisplayElement,...]

    def __post_init__(self):
        text(self.title);typed_tuple(self,'elements',DisplayElement)
        require(len({e.id for e in self.elements})==len(self.elements),'Duplicate display ID')


@dataclass(frozen=True)
class InternalEndpoint:
    child: str | None
    port: str

    def __post_init__(self):
        if self.child is not None: identifier(self.child)
        identifier(self.port)


@dataclass(frozen=True)
class InternalConnection:
    source: InternalEndpoint
    target: InternalEndpoint

    def __post_init__(self):
        require(isinstance(self.source,InternalEndpoint) and isinstance(self.target,InternalEndpoint),'Expected typed internal endpoints')


@dataclass(frozen=True)
class DescendantVisibility:
    mute_tiny_from_depth: int | None=None

    def __post_init__(self):
        if self.mute_tiny_from_depth is not None:
            integer(self.mute_tiny_from_depth,2,7,'tiny descendant depth')


def child_presentation(component,inherited):
    if component.children_presentation is Presentation.STANDARD: return inherited
    return Presentation.COMPACT if inherited is Presentation.STANDARD else Presentation.TINY


@dataclass(frozen=True)
class ComponentDefinition:
    id: str
    label: str
    ports: tuple[Port,...]
    children: tuple['ComponentDefinition',...]=()
    connections: tuple[InternalConnection,...]=()
    panel: ComponentPanel | None=None
    generator: bool=False
    children_presentation: Presentation=Presentation.STANDARD
    child_layout: ChildLayout=ChildLayout.FLOW
    child_columns: int=3
    descendant_visibility: DescendantVisibility=DescendantVisibility()
    exposed_interface_only: bool=False
    arrangement: PanelContainer | None=field(default=None,metadata={"identity":False})

    def __post_init__(self):
        identifier(self.id);text(self.label)
        typed_tuple(self,'ports',Port);typed_tuple(self,'children',ComponentDefinition);typed_tuple(self,'connections',InternalConnection)
        integer(self.child_columns,1,8,'child grid columns')
        require(isinstance(self.descendant_visibility,DescendantVisibility),'Expected typed descendant visibility')
        require(isinstance(self.child_layout,ChildLayout),'Expected typed child layout')
        require(self.children_presentation in (Presentation.STANDARD,Presentation.COMPACT),'Expected typed child presentation policy')
        require(type(self.exposed_interface_only) is bool,'Invalid exposed-interface presentation')
        require(type(self.generator) is bool,'Invalid generator declaration')
        require(self.panel is None or isinstance(self.panel,ComponentPanel),'Expected typed component panel')
        if self.arrangement is not None:
            from .panel_arrangement import validate_arrangement
            validate_arrangement(self.arrangement,(e.id for e in self.panel.elements) if self.panel else (), (c.id for c in self.children))
        require(len({p.id for p in self.ports})==len(self.ports),'Duplicate component port')
        require(len({c.id for c in self.children})==len(self.children),'Duplicate child component')
        require(len(self.children)<=32 and len(self.connections)<=128,'Component composition limit exceeded')
        require(len(set(self.connections))==len(self.connections),'Duplicate internal connection')
        incoming={};edges={c.id:set() for c in self.children}
        for connection in self.connections:
            for endpoint,source in ((connection.source,True),(connection.target,False)):
                component=self if endpoint.child is None else next((c for c in self.children if c.id==endpoint.child),None)
                require(component is not None,'Unknown internal component')
                port=component.port(endpoint.port)
                wanted=Direction.INPUT if source and endpoint.child is None or not source and endpoint.child is not None else Direction.OUTPUT
                require(port.direction is wanted,'Invalid internal port direction')
                if not source:
                    incoming[endpoint]=incoming.get(endpoint,0)+1
                    require(incoming[endpoint]<=1 or port.summing,'Internal input is not summing')
            a=self if connection.source.child is None else next(c for c in self.children if c.id==connection.source.child)
            b=self if connection.target.child is None else next(c for c in self.children if c.id==connection.target.child)
            require(a.port(connection.source.port).kind is b.port(connection.target.port).kind,'Internal port kind mismatch')
            if connection.source.child is not None and connection.target.child is not None:
                edges[connection.source.child].add(connection.target.child)
        if self.children:
            for child in self.children:
                for port in child.ports:
                    if port.direction is Direction.INPUT and port.required:
                        require(InternalEndpoint(child.id,port.id) in incoming,'Unconnected required internal input')
            for port in self.ports:
                if port.direction is Direction.OUTPUT and port.required:
                    require(InternalEndpoint(None,port.id) in incoming,'Unconnected required composite output')
        active=set();done=set()
        def visit(key):
            require(key not in active,'Internal component cycle')
            if key in done: return
            active.add(key)
            for child in edges[key]: visit(child)
            active.remove(key);done.add(key)
        for key in edges: visit(key)

    def port(self,id_):
        found=next((p for p in self.ports if p.id==id_),None)
        require(found is not None,f'Unknown port {self.id}/{id_}')
        return found

    @property
    def contains_generator(self):
        return self.generator or any(c.contains_generator for c in self.children)

    def walk(self,path=()):
        path=(*path,self.id)
        require(len(path)<=8,'Component depth exceeds eight')
        yield path,self
        for child in self.children: yield from child.walk(path)

    def validate_instrument(self):
        require(any(p.kind in (PortKind.MUSICAL,PortKind.PERFORMANCE) and p.direction is Direction.INPUT for p in self.ports) and self.contains_generator,
                'An instrument requires musical input and a waveform generator')


def audio_in(id_='in'): return Port(id_,PortKind.AUDIO,Direction.INPUT,True)
def audio_out(id_='out'): return Port(id_,PortKind.AUDIO,Direction.OUTPUT)
def musical_in(): return Port('notes',PortKind.MUSICAL,Direction.INPUT)


def performance_in(): return Port('notes',PortKind.PERFORMANCE,Direction.INPUT)
