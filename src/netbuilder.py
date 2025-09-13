import traci
from traci.exceptions import FatalTraCIError, TraCIException
import sumolib
import os
import sys
from lxml.etree import Element, tostring, XMLParser
from xml.etree import ElementTree
import netbuilder_utils as nu
import subprocess
import utils as u
import numpy as np




#-------------------------Constants and variables-----------------
# Vehicle colors
WHITE = (255,255,255)
RED = (255,0,0)
GREEN = (0,255,0)
BLUE = (0,0,255) # autonomous vehicle color




#-------------------------------------------------------

class NetElement(list):
    root_args = dict(nsmap= dict())
    def __init__(self, _name, *args, **kwargs):
        self._name = _name
        super().__init__(args)
        self._dict = kwargs

    @property
    def keys(self):
        return self._dict.keys()

    def values(self):
        return self._dict.values()
    
    def items(self):
        return self._dict.items()    

    def __getitem__(self, key):
        # if key is int or slice, use list's __getitem__
        if isinstance(key, (int, slice)):
            return super().__getitem__(key)
        # else, use dict's __getitem__
        return self._dict.__getitem__(key)    
    
    def __getattr__(self, key):
        # prevent access to 'array_struct'
        if key == 'array_struct':
            raise AttributeError
        # if key is in dict, return its value
        elif key in ['_dict', '_name']:
            return self.__dict__[key]    
        else:
            return self[key]

    def __setattr__(self, key, value):
        # prevent setting 'array_struct'
        if key == 'array_struct':
            raise AttributeError
        # if key is in dict, set its value
        elif key in ['_dict', '_name']:
            self.__dict__[key] = value
        else:
            self[key] = value

    def __repr__(self):
        return self.tostring().decode()

    def to_element(self, root = True):
        # create XML element with attributes from dict and child elements from list
        element = Element(
            self._name, 
            attrib = {key: nu.val_to_str(val) for key, val in self.items()}, 
            **(NetElement.root_args if root else {})
            )
        element.extend([item.to_element(root = False) for item in self if isinstance(item, NetElement)])
        return element
     
    def to_string(self):
        return tostring(self.to_element(), encoding='utf-8', xml_declaration=True)
    
    #TO DO
    # def to_path(self, path):
    #     path.save_bytes(self.to_string())
    def children(self, tag):
        return [item for item in self if item._name == tag]

    @classmethod
    def from_element(cls, element):
        # create NetElement from XML element
        return NetElement(
            element.tag,
            *(cls.from_element(child) for child in element),
            **element.attrib
        )

    @classmethod
    def from_string(cls, string):
        # create NetElement from XML string
        return cls.from_element(ElementTree.fromstring(string))


class Namespace(u.Namespace):
    @classmethod
    def format(cls, x):
        def helper(x):
            if isinstance(x, u.Entity):
                return f"{type(x).__name__}('{x.id}')"
            elif isinstance(x, (list, tuple, np.ndarray, set)):
                return [helper(i) for i in x]
            elif isinstance(x, dict):
                return {helper(key): helper(val) for key, val in x.items()}
            return x
        return u.format_yaml(helper(x))
    
    def __repr__(self):
        return Namespace.format(self)
    
#----- variables for sumo configuration -----
SPEED_MODE = Namespace(
    aggressive=0,
    obey_safe_speed=1,
    no_collide=7,
    right_of_way=25,
    all_checks=31
)

LC_MODE = Namespace(off=0, no_lat_collide=512, strategic=1621)

# Traffic light defaults
PROGRAM_ID = 1
MAX_GAP = 3.0
DETECTOR_GAP = 0.6
SHOW_DETECTORS = True

IDM = dict(
    accel=2.6,
    decel=4.5,
    tau=1.0,  # past 1 at sim_step=0.1 you no longer see waves
    minGap=2.5,
    maxSpeed=30,
    speedFactor=1.0,
    speedDev=0.1,
    impatience=0.5,
    delta=4,
    carFollowModel='IDM',
    sigma=0.2,
)

Krauss = dict(
    accel=2.6,
    decel=4.5,
    tau=1.0,
    minGap=2.5,
    sigma=0.5,
    maxSpeed=30,
    speedFactor=1.0,
    speedDev=0.1,
    impatience=0.5,
    carFollowModel='Krauss',
)

LC2013 = dict(
    laneChangeModel='LC2013',
    lcStrategic=1.0,
    lcCooperative=1.0,
    lcSpeedGain=1.0,
    lcKeepRight=1.0,
)

SL2015 = dict(
    laneChangeModel='SL2015',
    lcStrategic=1.0,
    lcCooperative=1.0,
    lcSpeedGain=1.0,
    lcKeepRight=1.0,
    lcLookAheadLeft=2.0,
    lcSpeedGainRight=1.0,
    lcSublane=1.0,
    lcPushy=0,
    lcPushyGap=0.6,
    lcAssertive=1,
    lcImpatience=0,
    lcTimeToImpatience=float('inf'),
    lcAccelLat=1.0,
)

def FLOW(id, type, route, departSpeed, departLane='random', vehsPerHour=None, probability=None, period=None, number=None):
    flow = Namespace(
        id=id,
        type=type,
        route=route,
        departSpeed=departSpeed,
        departLane=departLane,
        begin=1
    )
    flow.update(dict(number=number) if number else dict(end=86400))
    if vehsPerHour:
        flow.vehsPerHour = vehsPerHour
    elif probability:
        flow.probability = probability
    elif period:
        flow.period = period
    return flow
    
#collition action
COLLISION = Namespace(teleport='teleport', warn='warn', none='none', remove='remove')
    
class NetBuilder:
    def __init__(self):
        self.nodes = {} # dict of nodes
        self.edges = {} # dict of edges
        self.connections = {} # dict of connections
        self.additional = [] # list of additional elements

    def add_nodes(self, node_infos):
        """Add nodes to the network."""
        nodes = [NetElement('node', **node.setdefaults(id = f'n_{node.x}.{node.y}')) for node in node_infos]
        self.nodes.update((node.id, node) for node in nodes)
        ret = np.empty(len(nodes), dtype=object)
        #convert to numpy array
        for i, node in enumerate(nodes):
            ret[i] = node
        return ret


    def chain(self, nodes, lane_maps = None, edge_attrs = {}, route_id = None):
        # if edge_attrs is not a dict, assume it's a list of dicts
        edge_attrs = [edge_attrs] * (len(nodes) - 1) if isinstance(edge_attrs, dict) else edge_attrs 
        lane_maps = lane_maps or [{0 : 0} for _ in range(len(nodes) - 2)] # default lane maps
        num_lanes = ([len(lane) for lane in lane_maps] + [len(set(lane_maps[-1].values()))])# number of lanes for each edge
        # create edges as Net Element
        edges = [NetElement('edge', **{ 
                       'id':f'e_{node1.id}_{node2.id}', 
                       'from':node1.id, 
                       'to':node2.id, 
                       'length': np.sqrt((node1.x - node2.x)**2 + (node1.y - node2.y)**2),
                       'numLanes': numlane,
                       **edge
                       }) for node1, node2, numlane, edge in zip(nodes, nodes[1:], num_lanes, edge_attrs)]
        # create connections as Net Element
        connections = u.flatten([[NetElement('connection', **{
                'from': edges1.id,
                'to': edges2.id,
                'fromLane': from_,
                'toLane': to
            }) for from_, to in lane_map.items()] for edges1, edges2, lane_map in zip(edges, edges[1:], lane_maps)])
        # create route as Net Element
        # this route could change the traffic flow. this is TO DO
        route = NetElement('route',
                id=route_id or f'r_{len(self.additional)}',
                edges = ' '.join(edge.id for edge in edges)
        )

        # add edges and connections to the network
        self.edges.update((edge.id, edge) for edge in edges)
        self.connections.update(((conn['from'], conn.to, conn.fromLane, conn.toLane), conn) for conn in connections)
        self.additional.append(route)
        return edges, connections, route
    
    # return complete network as build
    def build(self):
        return NetElement('nodes', *self.nodes.values()), \
            NetElement('edges', *self.edges.values()), \
            NetElement('connections', *self.connections.values()), \
            *self.additional
    
class SumoDef:
    # Define the SUMO network structure
    # https://sumo.dlr.de/docs/NETCONVERT.html
    netconvert_args = {
        'node': 'n',
        'edge': 'e',
        'connections': 'x',
        'types': 't',
    }
    config_args = dict(
        net_file = 'net-file',
        route_files = 'route-files',
        additional_files = 'additional-files',
        gui = 'gui-settings-file',
    )
    file_args = set(netconvert_args.keys()) | set(config_args.keys())


    def __init__(self, sumo_path):
        self.sumo_path = sumo_path
        self.dir = sumo_path.res.rel() / 'sumo'
        if 'i_worker' in sumo_path:
            self.dir /= sumo_path.i_worker
        self.dir.mk() #
        self.sumo_cmd = None

    def save(self, *args, **kwargs):
        '''Save the SUMO network and configuration files.'''
        for arg in args:
            kwargs[arg._name] = path = self.dir / arg._name[:3] + '.xml' # save to sumo directory with prefix
            arg.to_path(path)
        return Namespace(**kwargs)
    
    def generate_net(self, **kwargs):
        net_args = Namespace(**kwargs.get(net_args, {})).setdefaults(**{
            'no-turnarounds': True
        })

        net_path = self.dir / 'net.xml'
        args = ['netconvert', 'o', net_path]
        for name, arg in SumoDef.netconvert_args.items():
            path = kwargs.pop(name, None)
            if path:
                args.append('--%s %s' % (arg, path))
        args.extend('--%s %s' % (key, nu.val_to_str(val)) for key, val in net_args.items())

        cmd = ' '.join(args)
        print('Generating net with command:', cmd)
        self.sumo_path.log(cmd)
        out, err = u.shell(cmd, stdout = None)
        if err:
            raise self.sumo_path.log(err)
        return net_path
    
    def generate_sumo(self, **kwargs):
        config = self.config
        gui_path = self.dir / 'gui.xml'
        NetElement('viewsettings',
                   NetElement('scheme', name = 'real world'),
                   NetElement('background',
                               backgroundcolor = '150, 150, 150',
                               showGrid ='0',
                               gridXSize = '100.00',
                               gridYSize = '100.00',)).to_path(gui_path)
        kwargs['gui'] = gui_path

        # https://sumo.dlr.de/docs/SUMO.html
        sumo_args = Namespace(
            **{arg : kwargs[key] for key, arg in SumoDef.config_args.items() if key in kwargs}, # only keep file args
            **kwargs.get('sumo_args', {})).setdefaults(**{
                'begin': 0, # start time
                'step-length': config.sim_step, # simulation step length
                'no-step-log': True, # disable step log
                'time-to-teleport': -1, # disable teleportation
                'no-warnings': config.get('no-warnings', True), # disable warnings
                'collision.action': COLLISION.remove, # warn on collision
                'collision.check-junctions': True, # check for collisions at junctions
                'max-depart-delay': config.get('max-depart-delay', 0.5), # max depart delay or 0.5s
                'random': True, # enable randomization
                'start': config.get('start', True)
        })
        cmd = ['sumo-gui' if config.render else 'sumo']
        for key, val in sumo_args.items():
            cmd.extend(['--%s' % key,nu.val_to_str(val)] if val is not None else [])
        config.log('Starting SUMO with command: %s' % ' '.join(cmd))
        return cmd
    
    def start_sumo(self, tc, tries = 3):
        for _ in range(tries):
            try:
                if tc and not 'TRACI_NO_LOAD' in os.environ:
                    tc.load(self.sumo_cmd[1:])
                else:
                    if tc:
                        tc.close()
                    else:
                        self.port = sumolib.miscutils.getFreeSocketPort()
                        # Taken from traci.start() but add DEVNULL here
                    process = subprocess.Popen(
                        self.sumo_cmd + ['--remote-port', str(self.port)], # specify the port
                        f'{self.port}', # specify the label
                        **u.dif(self.config.get('sumo_no_errors', True)), # suppress errors if specified
                        stderr = subprocess.DEVNULL # suppress errors 
                    )
                    return tc
            except traci.exceptions.FatalTraCIError as e:
                if tc:
                    tc.close()
                self.config.log('Restarting SUMO after error: %s' % e)
                tc= None
                    

if __name__ == '__main__':
    pass

   