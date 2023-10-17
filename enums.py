from hmac import HMAC
from queue import Queue


class COLOR:
    HEADER              = '\033[95m'
    OKBLUE              = '\033[94m'
    OKCYAN              = '\033[96m'
    OKGREEN             = '\033[92m'
    WARNING             = '\033[93m'
    FAIL                = '\033[91m'
    ENDC                = '\033[0m'
    BOLD                = '\033[1m'
    UNDERLINE           = '\033[4m'

class TRACK_DATA:
    ENTRIES             = 0
    EXITS               = 1
    DATA = 2

class POSTER_IDS:
    CID                   = "CID"
    FID                   = "FID"
    SID                   = "SID"

class GENERAL:
    CENTROID              = "CENTROID"
    BBOX                  = "BBOX" 
    DISAPPEARED           = "DISAPPEARED"
    IS_PRESENT            = "IS_PRESENT"
    TRACKED_PEOPLE        = "TRACKED_PEOPLE"
    POLYGON               = "POLYGON"
    DRAWING               = "DRAWING"
    MOUSE_POS             = "MOUSE_POS"
    POINTS                = "POINTS"
    ENTRIES               = "ENTRIES"
    EXITS                 = "EXITS"
    SORT                  = "SORT"
    CALIBRATED            = "CALIBRATED"
    CALIBRATION_COUNT     = "CALIBRATION_COUNT"
    CURR_INTERSECTIONS    = "CURR_INTERSECTIONS"
    THRESHOLD             = "THRESHOLD"
    ADULTS                = "ADULTS"
    KIDS                  = "KIDS"
    DATA                  = "DATA"
    T                     = "T"
    GD                    = "GD"
    E                     = "E"                                 # Emotion
    I                     = "I"                                # Intrusion (True:1, False:0)
    Q                     = "Q"                                 # Queue Length
    DIR                   = "DIR"           # Direction for customer journey (0=left, 1=right, 2=top, 3=bottom)
    MK                    = "MK"
    EMP                   = "EMP"
    EN                    = "EN"
    A                     = "A"
    ID                    = "ID"
    AGE_THRESHOLDS        = "AGE_THRESHOLDS"
    AUTHENTICATION_TOKEN  = "AUTHENTICATION_TOKEN"
    DONE                  = "DONE"
    CLASS_IDS             = "CLASS_IDS"
    LINE                  = "LINE"
    POLYGON_ENTRIES       = "POLYGON_ENTRIES"
    POLYGON_EXITS         = "POLYGON_EXITS"
    COUNT_TYPE            = "COUNT_TYPE"
    QUEUE                 = "QUEUE"
    OBSERVER_MEMORY_QUEUE = "OBSERVER_MEMORY_QUEUE"
    PERSON_OBJECTS        = "PERSON_OBJECTS"
    DETECTIONS            = "DETECTIONS"
    CURRENT_FRAME         = "CURRENT_FRAME"
    TRACKED_OBJECTS       = "TRACKED_OBJECTS"
    det                   = "det"
    ENTRY_AGE_THRESH      = "ENTRY_AGE_THRESH"
    EXIT_AGE_THRESH       = "EXIT_AGE_THRESH"
    IO_AGE                = "IO_AGE"
    CONFIG_JSON           = "CONFIG_JSON"
    STREAM_PROCESSING_DICT= "STREAM_PROCESSING_DICT"
    VIDEOCAPTURE          = "VIDEOCAPTURE"
    VIDEOFILENAME         = "VIDEOFILENAME"
    dt                    = "dt"  # dwell time object
    sec                   = "sec"
    SKILL                 = "SKILL"
    MALE_COUNT            = "MALE_COUNT"
    FEMALE_COUNT          = "FEMALE_COUNT"
    ADULT_COUNT           = "ADULT_COUNT"
    KID_COUNT             = "KID_COUNT"
    HM                    = "HM" # Heatmap 
    REGION_COUNT          = "REGION_COUNT"
    FRAME_COUNT           = "FRAME_COUNT"
    GLOBAL_PERSON_OBJECTS = "GLOBAL_PERSON_OBJECTS"
    VIDEO_TIMESTAMP       = "VIDEO_TIMESTAMP"
    VIDEO_FPS             = "VIDEO_FPS"
    STREAMS_PROCESSED     = "STREAMS_PROCESSED"
    CID                   = "CID"
    HEATMAP_X             = "HEATMAP_X"
    HEATMAP_Y             = "HEATMAP_Y"
    HEATMAP_XY            = "HEATMAP_XY"
    VIDEO_FRAMES          = "VIDEO_FRAMES"
    IS_INSIDE             = "IS_INSIDE"
    VIDEO_HEIGHT          = "VIDEO_HEIGHT"
    VIDEO_WIDTH           = "VIDEO_WIDTH"
    
class MODULE:
    ENTRY_EXIT          = 0
    HEIGHT              = 1
    GENDER              = 2

class PRIORITY:
    FIXED               = "FIXED"
    ROTATE              = "ROTATE"

class STATUS:
    START               = "START"
    STARTED             = "STARTED"
    STOP                = "STOP"
    STOPPED             = "STOPPED"
    QUEUED              = "QUEUED"
    RESTART             = "RESTART" 