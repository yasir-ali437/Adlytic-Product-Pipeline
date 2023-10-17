import cv2
import math
from urllib import request
from collections import OrderedDict
from enums import GENERAL as gnrl, POSTER_IDS
import os.path
from getmac import get_mac_address
from multiprocessing.connection import Listener
import yaml as yaml
import json
import numpy as np
import argparse
import urllib.request


class Helper: 
    @staticmethod
    def dist(p1, p2):
        return math.sqrt(((p1[0]-p2[0])**2)+((p1[1]-p2[1])**2))

    @staticmethod
    def tpeople_to_dict(arr): # Byte
        bboxes = OrderedDict()                                                                                                                          
        class_ids = OrderedDict()
        for obj in arr:
            x, y, w, h = obj.tlwh
            bboxes[obj.track_id] = [int(x), int(y), int(x + w), int(y + h)]
            class_ids[obj.track_id] = int(obj.class_id)
        return bboxes, class_ids

    @staticmethod
    def tpeople_to_dict_deepsort(lists): # DeepSort
        bboxes = OrderedDict()                                                                                                                          
        class_ids = OrderedDict()
        for list in lists:
            x, y, w, h = list[0]
            bboxes[list[1]] = [int(x), int(y), int(x + w), int(y + h)]
            class_ids[list[1]] = int(list[2])
        return bboxes, class_ids

    @staticmethod
    def get_point_location(line_p1, line_p2, p):
        return (p[0]-line_p1[0])*(line_p2[1]-line_p1[1]) - (p[1]-line_p1[1])*(line_p2[0]-line_p1[0])

    @staticmethod
    def slope(p1, p2):
        return (p2[1] - p1[1]) / (p2[0] - p1[0])

    @staticmethod
    def get_point_at_distance_from_line(line_p1, line_p2, n):
        d = Helper.find_distance(line_p1, line_p2)
        r = n / d                                                                   #segment ratio
        x = r * line_p2[0] + (1 - r) * line_p1[0]                                   #find point that divides the segment
        y = r * line_p2[1] + (1 - r) * line_p1[1]                                   #into the ratio (1-r)
        return [int(x), int(y)]

    @staticmethod
    def find_distance(p1, p2):
        return math.sqrt((p2[0] - p1[0])**2 + (p2[1] - p1[1])**2)

    @staticmethod
    def get_closest_line_segment(line_segments_mid_point, point):
        min = 99999999
        min_index = 0
        for index, mid_point in enumerate(line_segments_mid_point):
            dist = Helper.find_distance(point, mid_point)
            if dist < min:
                min = dist
                min_index = index
        return min_index

    @staticmethod
    def angle_of_line(p1, p2):
        slope = Helper.slope(p1, p2)
        angle_in_radians = math.atan(slope)
        angle_in_degree = math.degrees(angle_in_radians)
        if angle_in_degree < 0:
            angle_in_degree *= -1
        else:
            angle_in_degree = 180 - angle_in_degree
        print(Helper.rotate_vector(p2, angle_in_degree))
        return angle_in_degree

    @staticmethod
    def get_mid_point(p1, p2):
        return [int((p1[0] + p2[0])/2), int((p1[1]) + p2[1]/2)]

    @staticmethod
    def angle_of_vectors(vec1, vec2):
        dot_product = vec1[0]*vec2[0] + vec1[1]*vec2[1]
        vec1_mag = math.sqrt(vec1[0] * vec1[0] + vec1[1] * vec1[1])
        vec2_mag = math.sqrt(vec2[0] * vec2[0] + vec2[1] * vec2[1])
        angle = dot_product/(vec1_mag * vec2_mag)
        angle_in_degree = math.degrees(math.acos(angle))
        return angle_in_degree

    @staticmethod
    def rotate_vector(vec, angle):
        x = int(vec[0])*math.cos(angle) - int(vec[1])*math.sin(angle)
        y = int(vec[0])*math.sin(angle) + int(vec[1])*math.cos(angle)
        return [x, y]  
           
    @staticmethod
    def get_bottom_point_bbox(bbox):
        [x1, y1, x2, y2] = bbox
        return [x1 + (x2 - x1), y2]

    @staticmethod
    def get_bbox_height(bbox):
        return bbox[3] - bbox[1]

    @staticmethod
    def get_centroid(bbox):
        [x1, y1, x2, y2] = bbox
        return [x1 + ((x2 - x1)/2), y1 + ((y2 - y1)/2)]

    @staticmethod
    def ccw(A,B,C):
        return (C[1]-A[1]) * (B[0]-A[0]) > (B[1]-A[1]) * (C[0]-A[0])

    # Return true if line segments AB and CD intersect
    @staticmethod
    def intersect(A,B,C,D):
        return Helper.ccw(A,C,D) != Helper.ccw(B,C,D) and Helper.ccw(A,B,C) != Helper.ccw(A,B,D)

    @staticmethod
    def file_exists(path):
        return os.path.isfile(path)

    @staticmethod
    def get_poster_ids():
        try:
            data = Helper.read_file_all_lines('channel_authorization.txt')
            keys = OrderedDict()
            keys[POSTER_IDS.SID]                  = data[0]
            keys[POSTER_IDS.FID]                  = data[1]
            keys[POSTER_IDS.CID]                  = data[2]
            return keys
        except:
            return None

    def get_poster_ids_json(cid):
        #print("In get poster ids json")
        try:
            #f = open('channel_authorization.json')
            #f = open('camera_authorization.json')
            #data = json.loads(f)

            with open("/opt/camera_authorization.json", "r") as read_file:
                data = json.load(read_file)
            
            ch_data = data.get(cid)
            #print("CH DATA: ", ch_data)

            keys = OrderedDict()
            keys[POSTER_IDS.SID] = ch_data.get('sid')
            keys[POSTER_IDS.FID] = ch_data.get('fid')
            #keys[POSTER_IDS.CID] = camera_cid

            #f.close()
            return keys
        except Exception as e:
            print("In except: ", e)
            return None

    @staticmethod
    def get_authentication_token():
        try:
            data = Helper.read_file_all_lines('authorization.txt')
            return data[-1]
        except:
            return None

    @staticmethod
    def read_file_all_lines(path):
        try:
            f = open(path, 'r')
            lines = f.readlines()
            return [line.rstrip() for line in lines]
        except:
            return False

    @staticmethod
    def internet_available(host='http://google.com'):
        try:
            request.urlopen(host)
            return True
        except:
            return False

    @staticmethod
    def get_mac_address():
        return get_mac_address()
    
    @staticmethod
    def get_listener(port):
        address = ('localhost', port)
        authkey = bytes('secret password', 'utf-8')
        listener = Listener(address, authkey=authkey)
        conn = listener.accept()
        print("Connection:", listener.last_accepted)
        return conn

    @staticmethod
    def validate_stream_link(stream_link): # for validation of rtsp and singular file streamlinks
        if not stream_link:
            raise ValueError(f"Stream Link {stream_link} is not valid. Returning")
        cap = cv2.VideoCapture(stream_link)
        ret, frame = cap.read()
        if not ret:
            raise ValueError(f"Stream Link {stream_link} is not valid. Unable to read the frame")

    @staticmethod
    def validate_stream_link_folder(stream_link): # for validation of folder based multiple file streamlinks
        if not stream_link:
            raise ValueError(f"Stream Link {stream_link} is not valid. Returning")
        folder_path = os.path.isdir(stream_link)
        if not folder_path: 
            raise ValueError(f"Stream Link {stream_link} is not valid. The folder doesn't exist")
            
    @staticmethod
    def read_skill_args(skill_name):
        # Read the args to run from the yaml file
        with open("./config.yaml") as f:
            headers = yaml.load_all(f, Loader=yaml.FullLoader)
            for header in headers:
                args = header['skill_args'][skill_name]
        return args

    @staticmethod
    def read_video_path_args(name):
        # Read the args to run from the yaml file
        with open("./config.yaml") as f:
            headers = yaml.load_all(f, Loader=yaml.FullLoader)
            for header in headers:
                path = header['video_paths'][name]
        return path


    @staticmethod
    def read_cameras_to_process(object_name):
        # Read the args to run from the yaml file
        with open("./config.yaml") as f:
            headers = yaml.load_all(f, Loader=yaml.FullLoader)
            for header in headers:
                cameras = header['cameras_to_process'][object_name]
        return cameras

    @staticmethod
    def toworld(centers, F):

        imagepoint = [centers[0], centers[1], 1]
        worldpoint = np.array(np.dot(F, imagepoint))
        scalar = worldpoint[2]
        xworld = int(worldpoint[0]/scalar)
        yworld = int(worldpoint[1]/scalar)

        return (xworld, yworld)
    
    @staticmethod
    def read_poster_timedelay_value(name):
        with open("./config.yaml") as f:
            headers = yaml.load_all(f, Loader=yaml.FullLoader)
            for header in headers:
                path = header['data_poster_time_delay'][name]
        return path
    
    @staticmethod
    def build_argparser():
        parser = argparse.ArgumentParser(description ='Parse arguments')
     
        parser.add_argument('--write_output', action = 'store_true', help ='turn on video writing')
        parser.add_argument('--vid_writepath', type=str, default='./output_videos/out_val.avi', help='Output Video Path with .avi extension')
        parser.add_argument('--video_format', default="*'MPEG'", type=str, help="Video writer codec")
        parser.add_argument('--visualize', action='store_true', help='Visualize results')
        
        return parser.parse_args()

    @staticmethod
    def read_model_path_args(model_name):
        # Read the args to run from the yaml file
        with open("./config.yaml") as f:
            headers = yaml.load_all(f, Loader=yaml.FullLoader)
            for header in headers:
                path = header['model_paths'][model_name]
        return path
    
    @staticmethod
    def read_age_threshold_path(name):
        with open("./config.yaml") as f:
            headers = yaml.load_all(f, Loader=yaml.FullLoader)
            for header in headers:
                path = header['age_threshold_paths'][name]
        return path
    
    @staticmethod
    def is_internet_available(is_internet=True, debug=False):
        # TODO 2 replace google with server IP
        try: 
            urllib.request.urlopen('https://www.google.com', timeout=10)

        except Exception as e: 
            is_internet = False
            
        finally:
            if debug: 
                print("is_internet_available: " + str(is_internet))
            
            return is_internet
        
    @staticmethod
    def filter_detections_on_classes(detections, classid_to_include=[]):
        processed_detections = []
        for detection in detections:
            class_id = detection[5]
            if class_id in classid_to_include:
                processed_detections.append(detection)
        processed_detections = np.array(processed_detections)
        return processed_detections