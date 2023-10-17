import yaml as yaml
from helper import Helper as hlp


def get_module(module_name, stream_id):

    # General Modules
    if module_name == "ENTRY_EXIT_GENDER_AGE": 
        from modules.EntryExitModule.Footfall_Module import footfall_module
        return footfall_module(stream_id)
    if module_name == "ENTRY_EXIT": 
        from modules.EntryExitModule.Entry_Exit_Module import Entry_Exit_Module
        return Entry_Exit_Module(stream_id)
    if module_name == "JSON_TRACK_IDS":
        from modules.EntryExitModule.Entry_Exit_Module_json_track_ids import Entry_Exit_Module
        return Entry_Exit_Module(stream_id)
    # if module_name == "AGE_SURVEILLANCE_KMEANS":
    #     from modules.AgeSurveillanceModule.Age_KMeans_Module import Age_KMeans_Module
    #     return Age_KMeans_Module(stream_id)

    if module_name == "HEATMAP":
        #from modules.HeatmapModule.Heatmap_Module import Heatmap_Module
        from modules.HeatmapModule.Heatmap_Module_modified import Heatmap_Module
        return Heatmap_Module(stream_id)

    if module_name == "DWELL_TIME":
        #from modules.DwellTimeModule.Dwell_Time_Module import Zonal_Footfall_Dwell_Module 
        #from modules.DwellTimeModule.Dwell_Time_Module_trackid import Zonal_Footfall_Dwell_Module
        #from modules.DwellTimeModule.Dwell_Time_Module_trackid_switch_updated import Zonal_Footfall_Dwell_Module
        #from modules.DwellTimeModule.Dwell_Time_Module_trackid_multiple_dwell_regions import Zonal_Footfall_Dwell_Module

        # Latest code for multiple dwell regions track id switch logic
        from modules.DwellTimeModule.Dwell_Time_Module_trackid_multiple_dwell_regions_modified import Zonal_Footfall_Dwell_Module
        return Zonal_Footfall_Dwell_Module(stream_id)

    # Trackers
    if module_name == "DEEP_SORT":
        from modules.trackers.DeepSort.adlytic_tracker import Adlytic_Tracker_DeepSort
        return Adlytic_Tracker_DeepSort(stream_id)
    if module_name == "BYTE_TRACKER":
        from modules.trackers.ByteTrack.adlytic_tracker import Adlytic_YoloX_CPP_ByteTrack
        args = hlp.read_skill_args('byte_track')
        return Adlytic_YoloX_CPP_ByteTrack(stream_id, (args['img_size'], args['img_size']), (args['img_size'], args['img_size']))

    # Detectors/Classifers
    if module_name == "PERSON_DETECTOR_TORCH":
        from modules.adlytic_person_detector_yolov5.person_yolov5_detector_module import PersonYoloV5DetectorModuleTorch
        return PersonYoloV5DetectorModuleTorch(stream_id)
    if module_name == "PERSON_DETECTOR_TRT":
        from modules.adlytic_person_detector_yolov5.person_yolov5_detector_module_trt import PersonYoloV5DetectorModuleTrT
        return PersonYoloV5DetectorModuleTrT(stream_id)
    if module_name == "GENDER_DETECTOR_TORCH":
        from modules.adlytic_gender_detector_yolov5.gender_yolov5_detector_module import GenderYoloV5DetectorModuleTorch
        return GenderYoloV5DetectorModuleTorch(stream_id)
    if module_name == "GENDER_DETECTOR_TRT":
        from modules.adlytic_gender_detector_yolov5.gender_yolov5_detector_module_trt import GenderYoloV5DetectorModuleTrT
        return GenderYoloV5DetectorModuleTrT(stream_id)
