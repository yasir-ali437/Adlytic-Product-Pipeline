from shapely.geometry import Point, Polygon
from skill import Skill
from memory import Memory
from enums import COLOR as cl, GENERAL as gnrl
from visualizer import Visualizer
import copy
import cv2
import numpy as np
from helper import Helper as hlp
from objects import Objects as obj
from datetime import timedelta
import os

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

        self.hm_region = self.data[gnrl.POLYGON].get('heatmap') # Get heatmap object from API response
        self.heatmap_region = self.extract_heatmap_regions(self.hm_region)
        
        self.mapped_points = [] # list to store set of x-y coordinates of interest 

        # Hardcoded heatmap pixel threshold
        #self.pixel_threshold = 5 # modify according to needs

        # Heatmap threshold from API
        self.pixel_threshold = self.hm_region[0].get('heatmapThreshold')
        #print("Heatmap Pixel Threshold: ", self.pixel_threshold)

        self.heatmap_local_dict = {} # dict to store all values

        self.floor_dye_region = self.extract_floor_dye_regions(self.hm_region)

        self.homography = self.calculate_homography(self.hm_region)

        args = hlp.build_argparser()

        self.visualize = args.visualize
        self.write_output = args.write_output
        self.vid_writepath = args.vid_writepath
        self.video_format = args.video_format

        if self.visualize or self.write_output:
            self.visualizer = Visualizer(stream_id)

    def calculate_homography(self, hm_regions):

        hm_region = hm_regions[0]
        cam = hm_region.get('cam')

        floor_dye = hm_region.get('floor_dye')

        cam_points_list = []
        dye_points_list = []

        for i in cam:
            x = int(i.get('x'))
            y = int(i.get('y'))
            x_y = (x, y)
            cam_points_list.append(x_y)

        for j in floor_dye:
            x = int(j.get('x'))
            y = int(j.get('y'))
            x_y = (x, y)
            dye_points_list.append(x_y)

        np_cam = np.array(cam_points_list)
        np_dye = np.array(dye_points_list)

        h, status = cv2.findHomography(np_cam, np_dye)

        return h

    def extract_heatmap_regions(self, hm_regions):

        hm_region = hm_regions[0]
        cam = hm_region.get('cam')

        x_en = []
        y_en = []

        for i in cam:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        p_en = Polygon(list(zip(x_en, y_en)))

        return p_en

    def extract_floor_dye_regions(self, hm_regions):

        hm_region = hm_regions[0]
        floor_dye = hm_region.get('floor_dye') # floor dye coordinates

        x_en = []
        y_en = []

        for i in floor_dye:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        p_en = Polygon(list(zip(x_en, y_en))) # create floor dye polygon

        return p_en

    def project_footfalls(self, tracked_objects):
        if self.data[gnrl.FRAME_COUNT] == 1:
            self.video_time_stamp = self.data[gnrl.VIDEO_TIMESTAMP]

        self.video_time_stamp += timedelta(seconds=(1/(self.data[gnrl.VIDEO_FPS])))

        cid = self.data[gnrl.CID]
        
        for track in tracked_objects:

            identity = track.track_id

            x, y, w, h = track.tlwh
            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)

            # Bounding box lower center according to camera frame
            lower_center_xy = (((xmax - xmin)/2) + xmin, ymax)
            lower_center = Point(lower_center_xy)

            # Bounding box lower center according to floor dye
            bottom_center_xy = hlp.toworld(lower_center_xy, self.homography)
            bottom_center = Point(bottom_center_xy)  
       
            #person_info = self.data[gnrl.PERSON_OBJECTS][identity]
            person_info = obj.create_person_object(cid, id=identity, T=self.video_time_stamp, MK=-1, EMP=0)

            # Divide bbox width by pixel threshold to define lower center radius
            bbox_width = xmax - xmin
            bbox_width = int(bbox_width / self.pixel_threshold)
            
            center_x = lower_center_xy[0]
            center_y = lower_center_xy[1]

            # Calculate coordinates  
            radius_box_xmin = center_x - bbox_width
            radius_box_xmax = center_x + bbox_width
            radius_box_ymin = center_y - bbox_width
            radius_bbox_ymax = center_y + bbox_width

            # If person's lower center lies in heatmap region
            if Polygon(self.heatmap_region).contains(lower_center):
            #if Polygon(self.floor_dye_region).contains(bottom_center):
                if identity not in self.heatmap_local_dict:
                    self.heatmap_local_dict[identity] = {
                        "heatmap_points": [bottom_center_xy],
                        "previous_lower_center": lower_center_xy,
                        #"radius": (top_left, bottom_left, top_right, bottom_right),
                        "radius": (radius_box_xmin, radius_box_ymin, radius_box_xmax, radius_bbox_ymax),
                        "wait_timer": 0,
                    }

                elif identity in self.heatmap_local_dict:
                    previous_lc = self.heatmap_local_dict[identity]["previous_lower_center"]
                    radius_coords = self.heatmap_local_dict[identity]["radius"]

                    # Extract border coords of square region
                    radius_xmin = radius_coords[0]
                    radius_ymin = radius_coords[1]
                    radius_xmax = radius_coords[2]
                    radius_ymax = radius_coords[3]

                    # If lower center in current frame is equal to lower center in previous frame
                    if lower_center_xy == previous_lc:
                        continue

                    # If lower center in current frame falls inside lower center radius region
                    elif lower_center_xy[0] > radius_xmin and lower_center_xy[0] < radius_xmax and\
                        lower_center_xy[1] > radius_ymin and lower_center_xy[1] < radius_ymax:
                        continue

                self.heatmap_local_dict[identity]["heatmap_points"].append(bottom_center_xy)
                self.heatmap_local_dict[identity]["previous_lower_center"] = lower_center_xy
                self.heatmap_local_dict[identity]["radius"] = (radius_box_xmin, radius_box_ymin, radius_box_xmax, radius_bbox_ymax)
                self.mapped_points.append({'x':int(bottom_center_xy[0]), 'y':int(bottom_center_xy[1])})

                if self.mapped_points: # if not empty
                    for dict in self.mapped_points:
                        x = dict['x']
                        y = dict['y']

                        person_info[gnrl.HEATMAP_X] = x
                        person_info[gnrl.HEATMAP_Y] = y
                        person_info[gnrl.HEATMAP_XY] = str(x) + "_" + str(y)
                        
                    person_info[gnrl.SKILL] = 'heatmap' # save skill-name tag to blackboard for reference during data posting in data_poster.py

                    #self.data[gnrl.DATA][identity] = person_info  # save person's information to blackboard
                    self.data[gnrl.DATA].append(person_info) 

                # empty local heatmap data structures
                self.mapped_points = []
        
    def apply(self):
        frame = self.data[gnrl.CURRENT_FRAME].copy()
        tracked_objects = self.data[gnrl.TRACKED_OBJECTS]
        self.project_footfalls(tracked_objects)

        if self.visualize:    
            self.visualizer.show_custom_heatmap_lower_center(frame, self.pixel_threshold, self.data)
        
        if self.write_output:
            if self.data[gnrl.FRAME_COUNT] == 1:
                if not os.path.isdir(os.path.abspath(self.vid_writepath.split('/')[1])):
                    os.mkdir(os.path.abspath(self.vid_writepath.split('/')[1]))

                fps = self.data[gnrl.VIDEO_FPS]
                video_width = self.data[gnrl.VIDEO_WIDTH]
                video_height = self.data[gnrl.VIDEO_HEIGHT]
                size = (video_width, video_height)
                fourcc = cv2.VideoWriter_fourcc(*'MPEG')
                self.write_video = cv2.VideoWriter(self.vid_writepath, fourcc, fps, size)

                self.visualizer.show_custom_heatmap_lower_center_write_video(frame, self.write_video, self.pixel_threshold, self.data)

        return frame