#from configparser import ConfigParser
import ctypes
import datetime
import multiprocessing
import os
import time
import traceback

import cv2

import API_Utils
#from camera import Camera
from db import DB
from enums import GENERAL as gnrl
from helper import Helper as hlp
from logger import log
from memory import Memory
from objects import Objects as obj

from processor import StreamProcessor
#from processor_modified import StreamProcessor

#from profiler import do_cprofile
import glob
import shutil
#from datetime import datetime
import datetime


class Pipeline:
    stream_id = None
    db_conn = None
    db_args = None
    data = None
    stream_processor = None
    cameras_to_process = None 
    validation_cameras = None
    current_cid = None
    camera_video_path = None
    camera_features = None
    camera_sections = None

    @staticmethod
    def initialize_memory(id):
        memory = Memory.get_instance()
        Pipeline.data = memory.initialize_stream_memory(id, obj.create_stream_data_object())

    @staticmethod
    def initialize_configuration(id):
        print("-- Getting settings --")
        memory = Memory.get_instance()
        CONFIG_JSON = API_Utils.get_config()
        # print("PASS", CONFIG_JSON)
        Pipeline.data["CONFIG_JSON"] = CONFIG_JSON  

    @staticmethod
    def initialize_stream(stream_id, camera_vid_path):
        Pipeline.data["STREAM_PROCESSING_DICT"] = []

        #stream_link = camera_vid_path

        disk_path = hlp.read_video_path_args('disk_folder_path')

        if disk_path in camera_vid_path:
            stream_link = camera_vid_path
        else:
            stream_link = disk_path + camera_vid_path + "/"  # only camera_folder specified in dashboard

        #print("STREAM LINK: ", stream_link)

        try:
            hlp.validate_stream_link_folder(stream_link)

            stream_link_folder = stream_link + '*'
            channel_path = stream_link
            channel_path_glob = stream_link_folder
        
            if os.path.isdir(channel_path): # folder processing
                file_paths = sorted(glob.glob(channel_path_glob))
                for file_path in file_paths:
                    file_name = file_path.split("/")[-1]
                    channel_number = file_path.split("/")[-2]

                    video_id_array = file_name.split("_")[3]
    
                    time = datetime.datetime(int(video_id_array[:4]), int(video_id_array[4:6]), int(video_id_array[6:8]), int(video_id_array[8:10]), int(video_id_array[10:12]), int(video_id_array[12:]))

                    stream = cv2.VideoCapture(file_path)

                    #Pipeline.data["STREAM_PROCESSING_DICT"] = {time:{'cap': stream, 'stream_type': 'folder', 'filename': stream_link}}
                    Pipeline.data["STREAM_PROCESSING_DICT"].append({time:{'cap': stream, 'stream_type': 'folder', 'filepath': file_path, 'filename': file_name, 'channel_number': str(channel_number)}})

        except Exception as e:
            print("Exception occured, stream link is not valid", e)

    @staticmethod
    def initialize_polygons(cam_sections):
        Pipeline.data[gnrl.POLYGON] = cam_sections

    @staticmethod
    def initialize_database(stream_id, min_len=1, sleep_time=1, max_batch_size=10):
        seconds_to_wait = 10
        db_name = 'Adlytic_Stats.db'
        for _ in range(seconds_to_wait):
            Pipeline.db_conn = DB.connect_to_db(db_name)
            if DB.conn:
                break
            print("Retrying in 1 second.")
            time.sleep(1)

        if not DB.conn:
            raise ValueError(f'Error: Could not connect to db: {db_name}. pipeline.py')
        DB.init_db()
        Pipeline.db_args = [Pipeline.db_conn, stream_id, min_len, sleep_time, max_batch_size]
        DB.write(Pipeline.db_args)

    @staticmethod
    def init_pipeline(cam_video_path, cam_sections):
        stream_id = Pipeline.stream_id
        #Pipeline.initialize_memory(stream_id)
        #Pipeline.initialize_configuration(stream_id)
        Pipeline.initialize_stream(stream_id, cam_video_path)
        #Pipeline.initialize_polygons(cam_sections)
        #Pipeline.initialize_database(stream_id)

    @staticmethod
    def check_videos_on_disk(cam_video_path):
        #stream_link = cam_video_path  # /opt/disk_videos/camera_folder/ specified in dashboard

        disk_path = hlp.read_video_path_args('disk_folder_path')

        if disk_path in cam_video_path:
            stream_link = cam_video_path
        else:
            stream_link = disk_path + cam_video_path + "/"  # only camera_folder specified in dashboard

        #print("STREAM LINK: ", stream_link)

        hlp.validate_stream_link_folder(stream_link)

        channel_videos = []
        if os.path.isdir(stream_link): # folder processing

            for video in sorted(os.listdir(stream_link)):
                channel_videos.append(video)

            if len(channel_videos) == 0:
                return False
            else:
                return True

    @staticmethod
    #@do_cprofile # decorator for code profiling using cprofiler
    def run(pipeline_status, cam_video_path, cid, cam_features, cam_sections, is_inside_count, cam_priority):

        Pipeline.current_cid = cid
        Pipeline.camera_video_path = cam_video_path
        Pipeline.camera_features = cam_features
        Pipeline.camera_sections = cam_sections
        Pipeline.is_inside_count = is_inside_count

        Pipeline.stream_id = "adlytic-ai"
        Pipeline.initialize_memory(Pipeline.stream_id)
        #Pipeline.initialize_configuration(Pipeline.stream_id)
        Pipeline.initialize_database(Pipeline.stream_id)

        #Pipeline.init_pipeline(Pipeline.camera_video_path, Pipeline.camera_sections)
        Pipeline.initialize_polygons(Pipeline.camera_sections)

        Pipeline.stream_processor = StreamProcessor(Pipeline.stream_id, Pipeline.current_cid, Pipeline.camera_features, Pipeline.is_inside_count)
        stream = None

        while True:
            time.sleep(5)
            to_process = Pipeline.check_videos_on_disk(Pipeline.camera_video_path)

            #to_process = True   
            if to_process:    
                try:
                    Pipeline.init_pipeline(Pipeline.camera_video_path, Pipeline.camera_sections)
                    #print("######## STREAM DICT: " , Pipeline.data["STREAM_PROCESSING_DICT"], len(Pipeline.data["STREAM_PROCESSING_DICT"]))

                    if len(Pipeline.data["STREAM_PROCESSING_DICT"]) > 0:
                        Pipeline.validation_cameras = hlp.read_cameras_to_process('validation_cameras')
                    
                        for dict in Pipeline.data["STREAM_PROCESSING_DICT"]:
                            for key, value in dict.items():

                                stream = value['cap'] 
                                filepath = value['filepath']
                                filename = value['filename']
                                channel_number = value['channel_number']

                                Pipeline.data["VIDEOCAPTURE"] = stream
                                Pipeline.data["VIDEOFILENAME"] = filename

                                Pipeline.data["VIDEO_FPS"] = stream.get(cv2.CAP_PROP_FPS)
                                Pipeline.data["VIDEO_FRAMES"] = int(stream.get(cv2.CAP_PROP_FRAME_COUNT))
                                #print("Video frames: ", Pipeline.data["VIDEO_FRAMES"])

                                Pipeline.data["VIDEO_WIDTH"]  = int(stream.get(cv2.CAP_PROP_FRAME_WIDTH))
                                Pipeline.data["VIDEO_HEIGHT"] = int(stream.get(cv2.CAP_PROP_FRAME_HEIGHT))

                                #print("H: ", Pipeline.data["VIDEO_HEIGHT"])
                                #print("W: ", Pipeline.data["VIDEO_WIDTH"])

                                print("Video timestamp: ", key)

                                Pipeline.stream_processor.process(key)

                                #Pipeline.data[gnrl.STREAMS_PROCESSED] += 1
                                #del Pipeline.stream_processor

                                if channel_number in Pipeline.validation_cameras:
                                    if not os.path.exists("/opt/validation/"+str(channel_number)+"/"):
                                        os.makedirs("/opt/validation/"+str(channel_number)+"/")  
                                    shutil.move(filepath, os.path.join("/opt/validation/"+str(channel_number), filename))
                                else:        
                                    if not os.path.exists("/opt/processed/"+str(channel_number)+"/"):
                                        os.makedirs("/opt/processed/"+str(channel_number)+"/")  
                                    shutil.move(filepath, os.path.join("/opt/processed/"+str(channel_number), filename))

                                print("Finished processing video: ", filepath)
                                
                                # Wait for 5 secs before starting processing for next video
                                time.sleep(5)

                        dir_path_processed = '/opt/processed/*/*'
                        dir_path_validation = '/opt/validation/*/*'
                        
                        processed_path_files = glob.glob(dir_path_processed)
                        validation_path_files = glob.glob(dir_path_validation)

                        limit_hours_processed = 0
                        limit_hours_validation = 7   

                        threshold_processed = time.time() - limit_hours_processed * 86400
                        threshold_validation = time.time() - limit_hours_validation * 86400

                        for file in processed_path_files:
                            creation_time = os.stat(file).st_ctime
                            # print("creation time of file {} is {}".format(file, creation_time))

                            if creation_time < threshold_processed:
                                    os.remove(file)

                        for file in validation_path_files:
                            creation_time = os.stat(file).st_ctime

                            if creation_time < threshold_validation:
                                    os.remove(file)

                        Pipeline.data["STREAM_PROCESSING_DICT"] = []

                    #raise ValueError("Processing stopped because frame not found. pipeline.py")
                except Exception as e:
                    # traceback.print_exc()
                    error = traceback.format_exc()
                    print(error)
                    STATUS = error
                    # conn.send(STATUS)
                    pipeline_status.value = STATUS #ctypes.c_wchar_p(STATUS)
                    # print('\n----------------->\n' + STATUS + '\n<-----------------------\n\n\n')
                    return -1

            else:
                print("No videos present in camera directory: ", cam_video_path)
                STATUS = "NO_VIDEOS"
                if cam_priority!='FIXED':
                    pipeline_status.value = STATUS


if __name__ == "__main__":
    # conn = hlp.get_listener(6000)
    manager = multiprocessing.Manager()
    pipeline_status = manager.Value(ctypes.c_wchar_p, "OK")
    cam_video_path = "/opt/disk_videos/1/"
    cid = "629efdc113e4d9919353b437"
    Pipeline.run(pipeline_status, cam_video_path, cid)
