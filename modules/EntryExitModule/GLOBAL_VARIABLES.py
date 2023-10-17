
class AttrDict(dict):
    def __init__(self, *args, **kwargs):
        super(AttrDict, self).__init__(*args, **kwargs)
        self.__dict__ = self

CROP_SAVE_NUMBER = 0

######## COLORS FOR DIFFERENT POLYGONS ########

POLYGON_COLORS = {
    'ENTRY': (255,255,255),
    'EXIT': (0,0,125),
    'BBOX_AGE': (250,150,50),
    'ZONE': (35, 135, 235),
    'HEATMAP_PLOTS': (99,71,255),
    'NO-INTRUSION': (114,238,144),
    'INTRUSION': (184, 15, 10)

}

ADLYTIC_COLORS = AttrDict({ "orange": (30, 188, 243), 
                            "red": (2, 109, 230),
                            "light_orange": (99, 175, 255),
                            "green": (96, 174, 39),
                            "dark_red": (53, 67, 203),
                            "white": (0,0,0)})

VIDEO_START_TIME = None

INTRUSION_LIST = []
INTRUSION_VIDEO_NAME = None