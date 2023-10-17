#from ctypes import sizeof
#import os
#import cv2
#import numpy as np
#from os import listdir
#from os.path import isfile, join
import datetime
#import time
from shapely.geometry import Point, Polygon
from skill import Skill
from memory import Memory
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer
from collections import defaultdict
import copy

"""
    Heatmap Module is responsible for creating and managing
    heatmap application for a single stream.

    - Takes the map
    - Sets the polygons
    - Projects detections onto the map(x, y)
"""

class Heatmap_Module(Skill):

    def __init__(self, stream_id):
        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)

        self.hm_region = self.data[gnrl.POLYGON].get('heatmap') # Change key value as per API's response
        self.heatmap_region = self.extract_heatmap_regions(self.hm_region)
        
        self.already_registered = {} # hashmap to store the k-v pairs of track ids and corresponding lower centers
        self.mapped_points = [] # list to store set of x-y coordinates of interest 
        self.frame_count = 0 # keeping track of frame counts
        self.heatmap = [] # list to store payload before dispatch
        self.heatmap_dict = defaultdict(int) # default dictionary used to catch payload values correctly ,i.e., x (x coord), y (y coord),v (frequency), g (ignore)

        self.visualizer = Visualizer(stream_id)

        self.pixel_threshold = 5 # modify according to needs
        self.already_registered_region = {}

    def extract_heatmap_regions(self, hm_regions): # this function is tailor-made for a single entry-exit region pair, can be extended for multiple regions
        
        hm_region = hm_regions[0]
        cam = hm_region.get('cam') # heatmap camera coordinates

        x_en = []
        y_en = []

        for i in cam:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        p_en = Polygon(list(zip(x_en, y_en))) # create heatmap polygon

        return p_en

    def project_footfalls(self, tracked_objects):

        self.frame_count += 1
        person_info = None
        
        for track in tracked_objects:
        
            identity = track.track_id

            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)

            lower_center_xy = (((xmax - xmin)/2) + xmin, ymax)  
       
            lower_center = Point(lower_center_xy)
       
            person_info = self.data[gnrl.PERSON_OBJECTS][identity]

            #if not Polygon(self.heatmap_region).contains(lower_center): # if lower center is not within ROI do nothing
            #    continue

            #print("Lower center xy: ", lower_center_xy[0], lower_center_xy[1])
            
            ### Square around lower center code commented out
            center_x = lower_center_xy[0]
            center_y = lower_center_xy[1]

            # Square around bottom center (threshold of 5 pixels)
            top_left = (center_x - self.pixel_threshold, center_y + self.pixel_threshold)
            bottom_left = (center_x - self.pixel_threshold, center_y - self.pixel_threshold)
            top_right = (center_x + self.pixel_threshold, center_y + self.pixel_threshold)
            bottom_right = (center_x + self.pixel_threshold, center_y - self.pixel_threshold)

            if Polygon(self.heatmap_region).contains(lower_center):

                # For person in stationary position
                if identity in self.already_registered.keys():
                    bc = self.already_registered.get(identity)

                    if bc == lower_center: # if lower center for same identity is static then skip the particular identity and don't process data
                        #print("----------- SAME LC -----------") 
                        continue

                    ### Square around lower center code commented out 
                    region_coords = self.already_registered_region.get(identity)

                    # Extract border coords of square region
                    tl = region_coords[0]
                    bl = region_coords[1]
                    tr = region_coords[2]
                    br = region_coords[3]

                    # Check if lower center lies inside the square region
                    if lower_center_xy[0] > tl[0] and lower_center_xy[1] < tl[1] and lower_center_xy[0] > bl[0] and lower_center_xy[1] > bl[1]\
                        and lower_center_xy[0] < tr[0] and lower_center_xy[0] < tr[1] and lower_center_xy[0] < br[0] and lower_center_xy[1] > br[1]:
                        continue
                    
                self.already_registered_region.update({identity: (top_left, bottom_left, top_right, bottom_right)})

                #print("Registering LC")
                self.already_registered.update({identity: (lower_center)}) # update registered id and its corresponding lower center coordinate
                
                self.mapped_points.append({'x':int(lower_center_xy[0]), 'y':int(lower_center_xy[1])}) # append the lower center coordinates as a dictionary

        #if self.frame_count % 100 == 0:
        if self.frame_count % 100 == 0: # send heatmap pixel intensity detection data to blackboard after delay of 100 frames
            if self.mapped_points: # if not empty
                #print("############ ", self.mapped_points)
                for dict in self.mapped_points:
                    x = dict['x']
                    y = dict['y']
                    #print("Incrementing----")
                    self.heatmap_dict[(x,y)] += 1 # for hashmaps within mapped points add 1 to the particular (x,y) coordinate for every instance, this will result in k-v pairs with k holding x-y coordinates while v holding their frequency/intensity

                for k,v in self.heatmap_dict.items():
                    self.heatmap.append({'v': v, 'x': k[0] , 'y': k[1], 'g':-1}) # prepare heatmap data according to payload requirements

                # data posting to blackboard
                heatmap = copy.deepcopy(self.heatmap) # copy the list with reference
                person_info[gnrl.det] = heatmap # save heatmap data to blackboard
                person_info[gnrl.SKILL] = 'heatmap' # save skill-name tag to blackboard for reference during data posting in data_poster.py

                # save time to blackboard as per payload requirements
                time = str(datetime.datetime.now()).replace(' ', 'T') + 'Z'
                time = time.split('T')[0]
                time = time + 'T00:00:00.000Z'
                person_info[gnrl.T] = time

                #print("---- PERSON INFO ------------")
                #print(person_info)

                self.data[gnrl.DATA]['hm_person_info'] = person_info # save person's information to blackboard

                # empty local heatmap data structures
                self.already_registered={}
                self.mapped_points = []
                #self.heatmap=[]
                self.heatmap.clear()
                self.heatmap_dict=defaultdict(int)

        
    def apply(self):

        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]
        self.project_footfalls(tracked_objects)
        #self.visualizer.show_custom_heatmap_lower_center(frame, self.data)
        return frame