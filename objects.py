from queue import Queue
import string
from enums import GENERAL as gnrl, POSTER_IDS
from helper import Helper as hlp
import numpy as np
from collections import OrderedDict

class Objects:


    @staticmethod
    def create_person_object(centroid=None, bbox=None, disappeared=0, is_present=True):
        return [centroid, bbox, disappeared, is_present]

    @staticmethod
    def create_line_object(points=[], mouse_pos=[None, None], drawing=False):
        polygon = dict()
        polygon[gnrl.POINTS]    = points
        polygon[gnrl.MOUSE_POS] = mouse_pos
        polygon[gnrl.DRAWING]   = drawing
        return polygon
        
    @staticmethod
    def create_polygon_object(points=[], mouse_pos=[None, None], drawing=False):
        polygon = dict()
        polygon[gnrl.POINTS]    = points
        polygon[gnrl.MOUSE_POS] = mouse_pos
        polygon[gnrl.DRAWING]   = drawing
        return polygon

    @staticmethod
    def create_stream_data_object():
        data = dict()
        data[gnrl.DATA]                 = []
        data[gnrl.QUEUE]                = Queue(maxsize=0)
        data[gnrl.LINE]                 = Objects.create_line_object()
        data[gnrl.POLYGON]              = Objects.create_polygon_object()
        data[gnrl.TRACKED_PEOPLE]       = dict()
        data[gnrl.CURR_INTERSECTIONS]   = []
        data[gnrl.CALIBRATED]           = False
        data[gnrl.ENTRIES]              = 0
        data[gnrl.EXITS]                = 0
        data[gnrl.POLYGON_ENTRIES]      = 0
        data[gnrl.POLYGON_EXITS]        = 0
        data[gnrl.PERSON_OBJECTS]       = dict()
        data[gnrl.Q]                    = dict()
        data[gnrl.CONFIG_JSON]          = dict()
        data[gnrl.STREAM_PROCESSING_DICT] = dict() 
        data[gnrl.VIDEOCAPTURE]           = 0 
        data[gnrl.VIDEOFILENAME]          = 0 
        data[gnrl.MALE_COUNT]             = 0
        data[gnrl.FEMALE_COUNT]           = 0
        data[gnrl.REGION_COUNT]           = 0
        data[gnrl.ADULT_COUNT]            = 0
        data[gnrl.KID_COUNT]              = 0

        data[gnrl.FRAME_COUNT]            = 0
        data[gnrl.GLOBAL_PERSON_OBJECTS] = OrderedDict() 
        data[gnrl.VIDEO_TIMESTAMP]       = ""
        data[gnrl.VIDEO_FPS]            = 0
        data[gnrl.STREAMS_PROCESSED]    = 0
        data[gnrl.VIDEO_FRAMES]         = 0
        data[gnrl.IS_INSIDE]            = False

        data[gnrl.VIDEO_HEIGHT] = 0
        data[gnrl.VIDEO_WIDTH] = 0

        return data
    
    @staticmethod
    def create_person_object(cid, id=None, A=-1, T=None, GD=-1, MK=-1, EN=-1, EMP=-1):
        #poster_ids  = hlp.get_poster_ids()
        poster_ids = hlp.get_poster_ids_json(cid)
        #_cid        = poster_ids[POSTER_IDS.CID]
        _cid        = cid
        _fid        = poster_ids[POSTER_IDS.FID]
        _sid        = poster_ids[POSTER_IDS.SID]
        
        data = dict()
        data[gnrl.DONE]       = False
        data[gnrl.ID]         = id       
        data[POSTER_IDS.CID]  = _cid
        data[gnrl.A]          = A
        data[gnrl.T]          = T
        data[gnrl.GD]         = GD
        data[gnrl.MK]         = MK
        data[POSTER_IDS.FID]  = _fid
        data[gnrl.EN]         = EN
        data[POSTER_IDS.SID]  = _sid
        data[gnrl.EMP]        = EMP
        data[gnrl.det]        = [] # heatmap
        data[gnrl.I]          = ""
        data[gnrl.DIR]        = -1
        data[gnrl.Q]          = dict()
        data[gnrl.E]          = -1
        data[gnrl.dt]         = -1
        data[gnrl.sec]         = ""
        data[gnrl.SKILL]      = ""
        #data[gnrl.HM]        = [] # new heatmap
        data[gnrl.HEATMAP_X]  = ""
        data[gnrl.HEATMAP_Y]  = ""
        data[gnrl.HEATMAP_XY] = ""

        return data



