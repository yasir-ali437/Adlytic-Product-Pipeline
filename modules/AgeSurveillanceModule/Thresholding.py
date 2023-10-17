import sys
sys.path.append("..")
import os
import pickle
from skill import Skill
from shapely.geometry import Point, Polygon
from helper import Helper as hlp
from statistics import mode 
from enums import COLOR as cl, GENERAL as gnrl
import time
import datetime
from memory import Memory
from objects import Objects as obj
from modules.AgeSurveillanceModule.Processing import KMeans_height_threshold_computation
import numpy as np
from pathlib import Path
import os

"""
    Age thresholding module is responsible for computing the bbox height thresholds for segmentation of adults and kids on entries.

    - Takes the height and width of bbox from tracklets within ROIs for 24 hours and parses them to numpy arrays
    - Performs KMeans to segment the clusters
    - Exports the thresholds onto a blackboard object and a numpy (.npy) file to be used by the entry exit module for processing age of customers on footfall
    - Empties the dataframe after every 24 hours 
"""


class Age_Thresholding_Module(Skill):

    def __init__(self, stream_id):

        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)
        self.entry_exit_regions = self.data[gnrl.POLYGON].get('enx')
        self.p_en, self.p_ex = self.extract_entry_exit_regions(self.entry_exit_regions)
        self.array_entry_age_h = np.array([])
        self.array_entry_age_w = np.array([])
        self.array_entry_age_t = np.array([])
        self.age_stats = dict()
        self.kmeans_processing = KMeans_height_threshold_computation(self.stream_id)
        
        self.frame_counter = 0
        #self.vid_frame_count = self.data[gnrl.VIDEO_FRAMES]

    def extract_entry_exit_regions(self, entry_exit_regions): 

        entry_exit_region = entry_exit_regions[0]
        entry_region = entry_exit_region.get('en') 
        exit_region = entry_exit_region.get('ex') 
        x_en = []
        y_en = []
        x_ex = []
        y_ex = []

        for i in entry_region:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        for j in exit_region:
            x_ex.append(list(j.values())[0])
            y_ex.append(list(j.values())[1])

        p_en = Polygon(list(zip(x_en, y_en)))
        p_ex = Polygon(list(zip(x_ex, y_ex))) 

        return p_en, p_ex

    def age_height_thresholding(self, frame, tracked_objects):

        self.frame_counter += 1
        #print("FC in age thresholding: ", self.frame_counter)

        vid_frame_count = self.data["VIDEO_FRAMES"]

        for track in tracked_objects:
            
            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            body_crop = frame[ymin:ymax, xmin: xmax]

            lower_center = (((xmax - xmin)/2) + xmin, ymax)
            lower_center = Point(lower_center)

            identity = track.track_id

            if identity not in self.age_stats:
                        self.age_stats[identity] = {
                            "processed_count": 0 ,
                        } 

            # At most 5 detections per track id are considered
            #if self.p_en.contains(lower_center) and self.age_stats[identity]["processed_count"] != 5:
            if self.p_en.contains(lower_center) and self.age_stats[identity]["processed_count"] != 5:
                print("Track in entry region for age: ", identity)
    
                self.age_stats[identity]["processed_count"] += 1

                day = int((str(datetime.datetime.now())).split(' ')[0].split('-')[2]) 
                
                self.array_entry_age_h = np.append(self.array_entry_age_h, h)
                self.array_entry_age_w = np.append(self.array_entry_age_w, w)
                self.array_entry_age_t = np.append(self.array_entry_age_t, day)

        #print("------------ ", self.frame_counter, vid_frame_count)

        # Frame counter original value 10000
        if self.frame_counter % 1000 == 0 and not Path('./threshold_files/height.npy').is_file():
            #print("In frame counter IF condition")

            if not os.path.exists("./threshold_files/"):
                os.makedirs("./threshold_files/")

            np.save('./threshold_files/height.npy', self.array_entry_age_h)
            np.save('./threshold_files/width.npy', self.array_entry_age_w)
            np.save('./threshold_files/day.npy', self.array_entry_age_t)

            self.array_entry_age_h = np.array([])
            self.array_entry_age_w = np.array([])
            self.array_entry_age_t = np.array([])

        # Frame counter original value 10000
        elif self.frame_counter % 1000 == 0 and Path('./threshold_files/height.npy').is_file():
            #print("In frame counter FIRST ELSE IF condition")

            old_data_height = np.load('./threshold_files/height.npy')
            new_data_height = np.append(old_data_height, self.array_entry_age_h)
            old_data_width = np.load('./threshold_files/width.npy')
            new_data_width = np.append(old_data_width, self.array_entry_age_w)
            old_data_day = np.load('./threshold_files/day.npy')
            new_data_day = np.append(old_data_day, self.array_entry_age_t)

            os.remove('./threshold_files/height.npy')
            os.remove('./threshold_files/width.npy')
            os.remove('./threshold_files/day.npy')

            np.save('./threshold_files/height.npy', new_data_height)
            np.save('./threshold_files/width.npy', new_data_width)
            np.save('./threshold_files/day.npy', new_data_day)

            self.array_entry_age_h = np.array([])
            self.array_entry_age_w = np.array([])
            self.array_entry_age_t = np.array([])

            #print("HERE: ", new_data_day.max(), new_data_day.min())
            #self.kmeans_processing.entry_height_threshold(new_data_height, new_data_width)

            if new_data_day.max() - new_data_day.min() != 0: 
                self.kmeans_processing.entry_height_threshold(new_data_height, new_data_width)
                os.remove('./threshold_files/height.npy')
                os.remove('./threshold_files/width.npy')
                os.remove('./threshold_files/day.npy')
        
        elif self.frame_counter == vid_frame_count and Path('./threshold_files/height.npy').is_file():
            #print("In frame counter SECOND ELSE IF condition")

            old_data_height = np.load('./threshold_files/height.npy')
            new_data_height = np.append(old_data_height, self.array_entry_age_h)
            old_data_width = np.load('./threshold_files/width.npy')
            new_data_width = np.append(old_data_width, self.array_entry_age_w)
            old_data_day = np.load('./threshold_files/day.npy')
            new_data_day = np.append(old_data_day, self.array_entry_age_t)

            os.remove('./threshold_files/height.npy')
            os.remove('./threshold_files/width.npy')
            os.remove('./threshold_files/day.npy')

            np.save('./threshold_files/height.npy', new_data_height)
            np.save('./threshold_files/width.npy', new_data_width)
            np.save('./threshold_files/day.npy', new_data_day)

            self.array_entry_age_h = np.array([])
            self.array_entry_age_w = np.array([])
            self.array_entry_age_t = np.array([])

            #print("HERE: ", new_data_day.max(), new_data_day.min())
            self.kmeans_processing.entry_height_threshold(new_data_height, new_data_width)

            if new_data_day.max() - new_data_day.min() != 0: 
            
                self.kmeans_processing.entry_height_threshold(new_data_height, new_data_width)
                os.remove('./threshold_files/height.npy')
                os.remove('./threshold_files/width.npy')
                os.remove('./threshold_files/day.npy')

    

    def apply(self):
        #print("Age thresholding")
        frame = self.data["CURRENT_FRAME"].copy()
        tracked_objects = self.data["TRACKED_OBJECTS"]
        self.age_height_thresholding(frame, tracked_objects)
        return 