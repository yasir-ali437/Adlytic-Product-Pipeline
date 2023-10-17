import cv2
import numpy as np

from numpy.lib.function_base import place
# from memory import Memory
from enums import GENERAL as gnrl, MODULE as mod
from shapely.geometry import Point, Polygon

class Visualizer:

    def __init__(self, id, dim = (1280, 720), show_entry_exit=True, show_height=True, show_bboxes=True, text_color=(255, 255, 255), bbox_color=(50,150,250), bbox_thickness=1, polygon_color=(0,255,0), polygon_thickness=2, font=cv2.FONT_HERSHEY_PLAIN):
        self.id                     = id
        #self.global_img_np_array = np.zeros((512, 512))
        self.show_entry_exit        = show_entry_exit
        self.show_height            = show_height
        self.show_bboxes            = show_bboxes
        self.bbox_color             = bbox_color
        self.bbox_thickness         = bbox_thickness
        self.polygon_color          = polygon_color
        self.polygon_thickness      = polygon_thickness
        self.font                   = font
        self.text_color             = text_color
        # memory                      = Memory.get_instance()
        # self.data                   = memory.get_stream_data(self.id)
        self.time_prev              = 0
        self.curr_time              = 0
        self.text_y                 = 30
        self.dt = 0                      # variable for storing persistent dwell time values
        # cv2.namedWindow(str(self.id), cv2.WINDOW_NORMAL)
        # cv2.resizeWindow(str(self.id), dim)

        # For heatmap
        self.global_img_np_array = np.ones([512, 512], dtype = np.uint32)

    def draw_polygon(self, frame, polygon):
        polygon_points = polygon[gnrl.POINTS]
        mouse_pos = polygon[gnrl.MOUSE_POS]
        drawing = polygon[gnrl.DRAWING]
        frame = cv2.polylines(frame, [np.int32(polygon_points)], not drawing, self.polygon_color, self.polygon_thickness)
        if len(polygon_points) > 0 and drawing:
            frame = cv2.line(frame, tuple(polygon_points[-1]), tuple(mouse_pos), self.polygon_color, self.polygon_thickness)
        return frame

    def draw_points(self, frame, polygon_points):
        frame = cv2.polylines(frame, [np.int32(polygon_points)], True, self.polygon_color, self.polygon_thickness)
        return frame

    def draw_polygons(self, frame, polygons):
        polygons = polygons['entry_exit_regions'][0]

        entry_polygon = polygons["entry_polygon"]
        exit_polygon = polygons["exit_polygon"]
        region_id = polygons["region_id"]

        # entry_points = list(zip(*entry_polygon.exterior.coords.xy))
        # exit_points = list(zip(*exit_polygon.exterior.coords.xy))

        entry_points = list(entry_polygon.exterior.coords)[:-1]
        exit_points = list(exit_polygon.exterior.coords)[:-1]
        alpha = 0.3  #your transparency factor
        overlay = frame.copy()
        cv2.fillPoly(overlay, np.int32([entry_points]), (255,0,0))
        cv2.fillPoly(overlay, np.int32([exit_points]), (255,0,0))

        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)  #Adding(blending) both images

    def extract_entry_exit_regions(self, entry_exit_regions): # this function is tailor-made for a single entry-exit region pair, can be extended for multiple regions

        entry_exit_region = entry_exit_regions[0]
        entry_region = entry_exit_region.get('en') # entry region coordinates
        exit_region = entry_exit_region.get('ex') # exit region coordinates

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

        p_en = Polygon(list(zip(x_en, y_en))) # entry region polygon

        p_ex = Polygon(list(zip(x_ex, y_ex))) # exit region polygon

        return p_en, p_ex

    def draw_polygons_new_enx(self, frame, polygons):

        # Display entry/exit regions
        enex_polygons = polygons.get('enx')
        entry_polygon, exit_polygon = self.extract_entry_exit_regions(enex_polygons)

        entry_points = list(entry_polygon.exterior.coords)[:-1]
        exit_points = list(exit_polygon.exterior.coords)[:-1]

        alpha = 0.3  #transparency factor
        overlay = frame.copy()
        cv2.fillPoly(overlay, np.int32([entry_points]), (255,0,0)) # blue
        cv2.fillPoly(overlay, np.int32([exit_points]), (0,255,0)) # green

        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)  #Adding(blending) both images

        '''
        # Display dwell region
        dt_polygon = polygons.get('dt')
        sec_id, polygon = self.extract_dwell_regions(dt_polygon)
        dt_points = list(polygon.exterior.coords)[:-1]

        alpha_dt = 0.4
        cv2.fillPoly(overlay, np.int32([dt_points]), (0,0,255)) # red
        cv2.addWeighted(overlay, alpha_dt, frame, 1 - alpha, 0, frame)
        '''


    def extract_dwell_regions(self, dt_regions): # this function is tailor-made for a single entry-exit region pair, can be extended for multiple regions

        dt_region = dt_regions[0]
        cam = dt_region.get('cam') # entry region coordinates
        self.sec_id = dt_region.get('sec_id') # entry region coordinates

        x_en = []
        y_en = []

        
        for i in cam:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        p_en = Polygon(list(zip(x_en, y_en))) # entry region polygon

        return self.sec_id, p_en

    def draw_polygons_new_hm(self, frame, polygons):

        polygons = polygons.get('heatmap')
        polygon = self.extract_heatmap_regions(polygons)
        points = list(polygon.exterior.coords)[:-1]

        alpha = 0.2  #your transparency factor
        overlay = frame.copy()

        cv2.fillPoly(overlay, np.int32([points]), (255,0,0))
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)  #Adding(blending) both images

    
    def extract_heatmap_regions(self, hm_regions): # this function is tailor-made for a single heatmap region, can be extended for multiple regions

        dt_region = hm_regions[0]
        cam = dt_region.get('cam') # entry region coordinates
  
        x_en = []
        y_en = []

        
        for i in cam:
            x_en.append(list(i.values())[0])
            y_en.append(list(i.values())[1])

        p_en = Polygon(list(zip(x_en, y_en))) # entry region polygon

        return p_en

    def draw_polygons_new_dt(self, frame, polygons):

        polygons = polygons.get('dt')
        sec_id, polygon = self.extract_dwell_regions(polygons)
        points = list(polygon.exterior.coords)[:-1]

        alpha = 0.3  #your transparency factor
        overlay = frame.copy()

        cv2.fillPoly(overlay, np.int32([points]), (255,0,0))
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)  #Adding(blending) both images


    def draw_bboxes(self, frame, people):
        for key, person in people.items():
            [x1, y1, x2, y2] = person
            cv2.rectangle(frame, (x1, y1 - 20), (x1 + (x2 - x1), y1), (0, 0, 0), -1)
            cv2.putText(frame, "Id: " + str(key), (x1, y1 - 12), self.font, 0.6, (255, 255, 255), 1)
            cv2.rectangle(frame, (x1, y1), (x2, y2), self.bbox_color, 2)

    def tlwh_to_txtybxby(self, bbox_tlwh, width, height):
        x, y, w, h = bbox_tlwh
        tx = max(int(x), 0)
        bx = min(int(x+w), width-1)
        ty = max(int(y), 0)
        by = min(int(y+h), height-1)
        return tx, ty, bx, by

    def draw_text_with_background(self, frame, text, x, y):
        cv2.rectangle(frame, (x, y - 15), (100, y), (0, 0, 0), -1)
        cv2.putText(frame, text, (x, y), self.font, 1, self.text_color, 1)

    def show(self, frame, data=None, draw_polygon=True):
        if self.show_entry_exit:
            polygon = self.data[gnrl.POLYGON]
                
            if draw_polygon:
                polygons = data[gnrl.POLYGON]
                self.draw_polygons_new(frame, polygons)

            else:
                points = data[gnrl.LINE][gnrl.POINTS]
                self.draw_points(frame, points)
            self.draw_text_with_background(frame, "Entries:" + str(data.get(gnrl.POLYGON_ENTRIES)), 20, 50)
            self.draw_text_with_background(frame, "Exits:" + str(data.get(gnrl.POLYGON_EXITS)), 20, 70)
            # self.draw_text_with_background(frame, "Adults:" + str(data.get(gnrl.ADULTS)), 20, 50)
            # self.draw_text_with_background(frame, "Kids:" + str(data.get(gnrl.KIDS)), 20, 70)
            # self.draw_text_with_background(frame, "Intrusions:" + str(data.get(gnrl.POLYGON_ENTRIES)), 20, 50)

        if self.show_bboxes:
            # people = self.data[gnrl.TRACKED_PEOPLE]
            people = data[gnrl.TRACKED_PEOPLE]
            self.draw_bboxes(frame, people)
        cv2.imshow(str(self.id), frame)
        cv2.waitKey(1)

    def draw_bboxes_tracker(self, frame, tracked_people):
        
        for obj in tracked_people:
            x, y, w, h = obj.tlwh
            #print("#### ", obj.track_id)

            x = int(x)
            y = int(y)
            w = int(w)
            h = int(h)
      
            cv2.rectangle(frame, (x, y), (x+w, y+h), self.bbox_color, 2)
            cv2.putText(frame, str(obj.track_id), (x, y - 2), 0, 2 / 3, (0, 255, 0), thickness=2, lineType=cv2.LINE_AA)

    def draw_bboxes_tracker_gender(self, frame, tracked_people):
        
        gender = None
        for obj in tracked_people:
            x, y, w, h = obj.tlwh
            #print("#### ", obj.track_id)
            class_id = obj.class_id

            if class_id == 0:
                gender = "M"
            else:
                gender = "F"

            x = int(x)
            y = int(y)
            w = int(w)
            h = int(h)
      
            cv2.rectangle(frame, (x, y), (x+w, y+h), self.bbox_color, 2)
            cv2.putText(frame, "T:" + str(obj.track_id) + ",G:" + gender, (x, y - 2), 0, 2 / 3, (0, 255, 0), thickness=2, lineType=cv2.LINE_AA)

    def draw_bboxes_tracker_radius(self, frame, tracked_people, pixel_threshold):
        
        gender = None
        for obj in tracked_people:
            x, y, w, h = obj.tlwh
            #print("#### ", obj.track_id)
            class_id = obj.class_id

            xmin, ymin, xmax, ymax = int(x), int(y), int(x+w), int(y+h)
            lower_center_xy = (int(((xmax - xmin)/2)) + xmin, ymax)

            if class_id == 0:
                gender = "M"
            else:
                gender = "F"

            x = int(x)
            y = int(y)
            w = int(w)
            h = int(h)
      
            cv2.rectangle(frame, (x, y), (x+w, y+h), self.bbox_color, 2)
            cv2.putText(frame, "T:" + str(obj.track_id) + ",G:" + gender, (x, y - 2), 0, 2 / 3, (0, 255, 0), thickness=2, lineType=cv2.LINE_AA)

            # Radius of circle
            radius = 4
            
            # Blue color in BGR
            circle_color = (255, 0, 0)
            
            # Line thickness of 2 px
            thickness = -1
            
            cv2.circle(frame, lower_center_xy, radius, circle_color, thickness)

            bbox_width = xmax - xmin
            bbox_width = int(bbox_width / pixel_threshold)
            
            center_x = lower_center_xy[0]
            center_y = lower_center_xy[1]

            top_left = (center_x - bbox_width, center_y + bbox_width)
            bottom_left = (center_x - bbox_width, center_y - bbox_width)
            top_right = (center_x + bbox_width, center_y + bbox_width)
            bottom_right = (center_x + bbox_width, center_y - bbox_width)

            rect_color = (0, 0, 255)
            cv2.rectangle(frame, top_left, bottom_right, rect_color, 2)
   
        
    
    def show_tracker(self, frame, tracked_people): # show tracker bboxes only
        if self.show_bboxes:
            people = tracked_people
            # print("people", type(people), people)
            self.draw_bboxes_tracker(frame, people)
        cv2.imshow(str(self.id), frame)
        cv2.waitKey(1)

    def draw_bboxes_detections(self, frame, detections):
        for det in detections:
            x, y, w, h = det[:4]
            x = int(x)
            y = int(y)
            w = int(w)
            h = int(h)
            cv2.rectangle(frame, (x, y), (x+w, y+h), self.bbox_color, 1)

    def show_detector(self, frame, detections): # show detector bboxes only
        if self.show_bboxes:
            detection = detections
            # print("detection", type(detection), detection)
            self.draw_bboxes_detections(frame, detections)
        cv2.imshow(str(self.id), frame)
        cv2.waitKey(1)

    def show_custom_enx(self, frame, data=None): # custom made for entry exit module for new gpu pipeline
     
            polygons = data[gnrl.POLYGON]
            self.draw_polygons_new_enx(frame, polygons)

            self.draw_text_with_background(frame, "Entries:" + str(data.get(gnrl.POLYGON_ENTRIES)), 20, 50)
            self.draw_text_with_background(frame, "Exits:" + str(data.get(gnrl.POLYGON_EXITS)), 20, 70)
            self.draw_text_with_background(frame, "Male:" + str(data.get(gnrl.MALE_COUNT)), 20, 110)
            self.draw_text_with_background(frame, "Female:" + str(data.get(gnrl.FEMALE_COUNT)), 20, 130)
            self.draw_text_with_background(frame, "Adult:" + str(data.get(gnrl.ADULT_COUNT)), 20, 170)
            self.draw_text_with_background(frame, "Kid:" + str(data.get(gnrl.KID_COUNT)), 20, 190)

            people = data[gnrl.TRACKED_OBJECTS]
            self.draw_bboxes_tracker_gender(frame, people)

            cv2.imshow(str(self.id), frame)
            cv2.waitKey(1)

    def show_custom_enx_write_video(self, frame, write_video, data=None): # custom made for entry exit module for new gpu pipeline
     
            polygons = data[gnrl.POLYGON]
            self.draw_polygons_new_enx(frame, polygons)

            self.draw_text_with_background(frame, "Entries:" + str(data.get(gnrl.POLYGON_ENTRIES)), 20, 50)
            self.draw_text_with_background(frame, "Exits:" + str(data.get(gnrl.POLYGON_EXITS)), 20, 70)
            self.draw_text_with_background(frame, "Male:" + str(data.get(gnrl.MALE_COUNT)), 20, 110)
            self.draw_text_with_background(frame, "Female:" + str(data.get(gnrl.FEMALE_COUNT)), 20, 130)
            self.draw_text_with_background(frame, "Adult:" + str(data.get(gnrl.ADULT_COUNT)), 20, 170)
            self.draw_text_with_background(frame, "Kid:" + str(data.get(gnrl.KID_COUNT)), 20, 190)

            people = data[gnrl.TRACKED_OBJECTS]
            self.draw_bboxes_tracker_gender(frame, people)

            write_video.write(frame)

            #cv2.imshow(str(self.id), frame)
            #cv2.waitKey(1)

    def show_trackids_bboxes(self, frame, write_video, data=None):

        people = data[gnrl.TRACKED_OBJECTS]
        self.draw_bboxes_tracker(frame, people)

        write_video.write(frame)

        # cv2.imshow(str(self.id), frame)
        # cv2.waitKey(1)


    def show_customer_journey(self, frame, direction_stats, data=None):
        polygons = data[gnrl.POLYGON]
        self.draw_polygons_new_dt(frame, polygons)

        i = 1
        for key, value in direction_stats.items():
            value = dict(value)
            self.draw_text_with_background(frame, f"{key} {str(value)}", 20, 30*i)
            i+=1

        people = data[gnrl.TRACKED_OBJECTS]
        self.draw_bboxes_tracker(frame, people)

        cv2.imshow(str(self.id), frame)
        cv2.waitKey(1)


    def show_custom_dt(self, frame, data=None): # custom made for dwell module for new gpu pipeline
     
            polygons = data[gnrl.POLYGON]
            self.draw_polygons_new_dt(frame, polygons)

            DT = data.get(gnrl.DATA).get(-1, {}).get('dt')
            #SI = data.get(gnrl.DATA).get(-1, {}).get('sec')
            #TI = data.get(gnrl.DATA).get(-1, {}).get('TRACK_ID')

            #print("SI: ", SI)
            #print("TI: ", TI)
            #print(data)
            
            if DT is not None:
                self.dt = DT

            # data.get(gnrl.sec)
            #print("Sec id in visualizer: ", data.get(gnrl.sec))
           
            #self.draw_text_with_background(frame, "Section ID:" + str(SI), 20, 50)
            #self.draw_text_with_background(frame, "Track ID:" + str(TI), 20, 50)
            self.draw_text_with_background(frame, "Region Count:" + str(data.get(gnrl.REGION_COUNT)), 20, 50)
            self.draw_text_with_background(frame, "Dwell time(s):" + str(self.dt), 20, 70)
            
            people = data[gnrl.TRACKED_OBJECTS]
            self.draw_bboxes_tracker(frame, people)

            cv2.imshow(str(self.id), frame)
            cv2.waitKey(1)

    def show_custom_dt_new(self, frame, shrunk_polygon, bbox_radius_threshold, data=None): # custom made for dwell module for new gpu pipeline
     
            polygons = data[gnrl.POLYGON]
            #self.draw_polygons_new_dt(frame, polygons)
            self.draw_both_dt_polygons(frame, polygons, shrunk_polygon)

            DT = data.get(gnrl.DATA).get(-1, {}).get('dt')
            #SI = data.get(gnrl.DATA).get(-1, {}).get('sec')
            #TI = data.get(gnrl.DATA).get(-1, {}).get('TRACK_ID')

            #print("SI: ", SI)
            #print("TI: ", TI)
            #print(data)
            
            if DT is not None:
                self.dt = DT

            # data.get(gnrl.sec)
            #print("Sec id in visualizer: ", data.get(gnrl.sec))
           
            #self.draw_text_with_background(frame, "Section ID:" + str(SI), 20, 50)
            #self.draw_text_with_background(frame, "Track ID:" + str(TI), 20, 50)
            #self.draw_text_with_background(frame, "Region Count:" + str(data.get(gnrl.REGION_COUNT)), 20, 50)
            self.draw_text_with_background(frame, "Dwell time(s):" + str(self.dt), 20, 50)
            
            people = data[gnrl.TRACKED_OBJECTS]
            #self.draw_bboxes_tracker(frame, people)
            self.draw_bboxes_tracker_radius(frame, people, bbox_radius_threshold)

            cv2.imshow(str(self.id), frame)
            cv2.waitKey(1)

    def show_custom_dt_new_write_video(self, frame, shrunk_polygon, write_video, bbox_radius_threshold, data=None): # custom made for dwell module for new gpu pipeline
     
            polygons = data[gnrl.POLYGON]
            #self.draw_polygons_new_dt(frame, polygons)
            self.draw_both_dt_polygons(frame, polygons, shrunk_polygon)

            DT = data.get(gnrl.DATA).get(-1, {}).get('dt')
            #SI = data.get(gnrl.DATA).get(-1, {}).get('sec')
            #TI = data.get(gnrl.DATA).get(-1, {}).get('TRACK_ID')

            #print("SI: ", SI)
            #print("TI: ", TI)
            #print(data)
            
            if DT is not None:
                self.dt = DT

            # data.get(gnrl.sec)
            #print("Sec id in visualizer: ", data.get(gnrl.sec))
           
            #self.draw_text_with_background(frame, "Section ID:" + str(SI), 20, 50)
            #self.draw_text_with_background(frame, "Track ID:" + str(TI), 20, 50)
            #self.draw_text_with_background(frame, "Region Count:" + str(data.get(gnrl.REGION_COUNT)), 20, 50)
            self.draw_text_with_background(frame, "Dwell time(s):" + str(self.dt), 20, 50)
            
            people = data[gnrl.TRACKED_OBJECTS]
            #self.draw_bboxes_tracker(frame, people)
            self.draw_bboxes_tracker_radius(frame, people, bbox_radius_threshold)

            write_video.write(frame)

            # cv2.imshow(str(self.id), frame)
            # cv2.waitKey(1)

    def show_multiple_dwell_regions(self, frame, dwell_regions, bbox_radius_threshold, data=None):
     
        self.draw_dwell_shrunken_polygons(frame, dwell_regions)

        DT = data.get(gnrl.DATA).get(-1, {}).get('dt')

        if DT is not None:
            self.dt = DT

        #self.draw_text_with_background(frame, "Dwell time(s):" + str(self.dt), 20, 50)
        
        people = data[gnrl.TRACKED_OBJECTS]
        #self.draw_bboxes_tracker(frame, people)
        self.draw_bboxes_tracker_radius(frame, people, bbox_radius_threshold)

        cv2.imshow(str(self.id), frame)
        cv2.waitKey(1)

    def show_multiple_dwell_regions_write_video(self, frame, dwell_regions, write_video, bbox_radius_threshold, data=None):
     
        self.draw_dwell_shrunken_polygons(frame, dwell_regions)

        DT = data.get(gnrl.DATA).get(-1, {}).get('dt')

        if DT is not None:
            self.dt = DT

        #self.draw_text_with_background(frame, "Dwell time(s):" + str(self.dt), 20, 50)
        
        people = data[gnrl.TRACKED_OBJECTS]
        #self.draw_bboxes_tracker(frame, people)
        self.draw_bboxes_tracker_radius(frame, people, bbox_radius_threshold)

        write_video.write(frame)


    def draw_both_dt_polygons(self, frame, polygons, shrunk_polygon):
        polygons = polygons.get('dt')
        sec_id, polygon = self.extract_dwell_regions(polygons)
        #print("Dwell polygon: ", polygon)
        points = list(polygon.exterior.coords)[:-1]

        # Lower value means region is more transparent
        alpha = 0.1  #your transparency factor
        overlay = frame.copy()

        # green color for whole region
        cv2.fillPoly(overlay, np.int32([points]), (255,0,0))
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)  #Adding(blending) both images

        # Shrunken region
        points_s = list(shrunk_polygon.exterior.coords)[:-1]
        alpha_s = 0.3  #your transparency factor

        # red color for shrunken region
        cv2.fillPoly(overlay, np.int32([points_s]), (0,0,255))
        cv2.addWeighted(overlay, alpha_s, frame, 1 - alpha_s, 0, frame)  #Adding(blending) both images

        #cv2.imshow(str(self.id), frame)
        #cv2.waitKey(1)

    def draw_dwell_shrunken_polygons(self, frame, dwell_regions):
        #polygons = polygons.get('dt')
        #sec_id, polygon = self.extract_dwell_regions(polygons)
        #print("Dwell polygon: ", polygon)

        for dt_record in dwell_regions:
            dt_polygon = dt_record.get('polygon')
            points = list(dt_polygon.exterior.coords)[:-1]

            # Lower value means region is more transparent
            alpha = 0.1  #your transparency factor
            overlay = frame.copy()

            # green color for whole region
            cv2.fillPoly(overlay, np.int32([points]), (255,0,0))
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)  #Adding(blending) both images

            # Shrunken region

            shrunken_polygon = dt_record.get('shrunken_polygon')
            points_s = list(shrunken_polygon.exterior.coords)[:-1]
            alpha_s = 0.3  #your transparency factor

            # red color for shrunken region
            cv2.fillPoly(overlay, np.int32([points_s]), (0,0,255))
            cv2.addWeighted(overlay, alpha_s, frame, 1 - alpha_s, 0, frame)  #Adding(blending) both images

        #cv2.imshow(str(self.id), frame)
        #cv2.waitKey(1)



    def show_region_count(self, frame, data=None): # show region count for new gpu pipeline

        polygons = data[gnrl.POLYGON]
        self.draw_polygons_new_dt(frame, polygons)

        self.draw_text_with_background(frame, "Region Count:" + str(data.get(gnrl.REGION_COUNT)), 20, 50)

        people = data[gnrl.TRACKED_OBJECTS]
        self.draw_bboxes_tracker(frame, people)

        cv2.imshow(str(self.id), frame)
        cv2.waitKey(1)

    
    def show_custom_heatmap_lower_center(self, frame, pixel_threshold, data=None): # custom made for heatmap module for new gpu pipeline
            #print("Visualize heatmap")

            #self.global_img_np_array = np.zeros((512, 512))
            super_imposed_img = None

            #frame = cv2.resize(frame, (720, 720))

            frame_0 = frame.copy()
     
            polygons = data[gnrl.POLYGON]
            self.draw_polygons_new_hm(frame, polygons)

            heatmap_detections = data.get(gnrl.DATA, {}).get('hm_person_info', {}).get(gnrl.HM, [])

            #print("---- Heatmap detections: ", heatmap_detections)

            #print("$$$$$$$$ ", self.global_img_np_array)
            
            if len(heatmap_detections) > 0:
                for detection in heatmap_detections:
                    #print("In for loop")
                    x, y, v = detection['x'], detection['y'], detection['v']

                    #print("&&&&& v: ", v)
                    
                    # Increment frequency counter for bottom center coordinates
                    self.global_img_np_array[x, y] += v

                # Heatmap array preprocessing
                global_img_np_array_norm = (self.global_img_np_array - self.global_img_np_array.min()) / (self.global_img_np_array.max() - 
                    self.global_img_np_array.min()) * 255
                global_img_np_array_norm = global_img_np_array_norm.astype('uint8')

                # Apply Gaussian blur and draw heatmap
                global_img_np_array_norm = cv2.GaussianBlur(global_img_np_array_norm,(9,9), 0)
                heatmap_img = cv2.applyColorMap(global_img_np_array_norm, cv2.COLORMAP_JET)

                #heatmap_img = cv2.flip(heatmap_img, 1)
                #heatmap_img = cv2.rotate(heatmap_img, cv2.ROTATE_180)

                # Overlay heatmap on video frames
                super_imposed_img = cv2.addWeighted(heatmap_img, 0.5, frame_0, 0.5, 0)

                #print("Visualize heatmap")

                # Visualize heatmap 
                cv2.imshow('Heatmap', super_imposed_img)
                cv2.waitKey(1)

            tracked_people = data[gnrl.TRACKED_OBJECTS]
            self.draw_bboxes_tracker_radius(frame, tracked_people, pixel_threshold)

            cv2.imshow(str(self.id), frame)
            cv2.waitKey(1)

    def show_custom_heatmap_lower_center_write_video(self, frame, write_video, pixel_threshold, data=None): # custom made for heatmap module for new gpu pipeline

            super_imposed_img = None

            frame_0 = frame.copy()
     
            polygons = data[gnrl.POLYGON]
            self.draw_polygons_new_hm(frame, polygons)

            heatmap_detections = data.get(gnrl.DATA, {}).get('hm_person_info', {}).get(gnrl.HM, [])
            
            if len(heatmap_detections) > 0:
                for detection in heatmap_detections:
                    #print("In for loop")
                    x, y, v = detection['x'], detection['y'], detection['v']

                    # Increment frequency counter for bottom center coordinates
                    self.global_img_np_array[x, y] += v

                # Heatmap array preprocessing
                global_img_np_array_norm = (self.global_img_np_array - self.global_img_np_array.min()) / (self.global_img_np_array.max() - 
                    self.global_img_np_array.min()) * 255
                global_img_np_array_norm = global_img_np_array_norm.astype('uint8')

                # Apply Gaussian blur and draw heatmap
                global_img_np_array_norm = cv2.GaussianBlur(global_img_np_array_norm,(9,9), 0)
                heatmap_img = cv2.applyColorMap(global_img_np_array_norm, cv2.COLORMAP_JET)

                # Overlay heatmap on video frames
                super_imposed_img = cv2.addWeighted(heatmap_img, 0.5, frame_0, 0.5, 0)

                # Visualize heatmap 
                cv2.imshow('Heatmap', super_imposed_img)
                cv2.waitKey(1)

            tracked_people = data[gnrl.TRACKED_OBJECTS]
            self.draw_bboxes_tracker_radius(frame, tracked_people, pixel_threshold)

            write_video.write(frame)
    
    def show_custom_dt_multiple_region(self, frame, data=None): # custom made for dwell module for new gpu pipeline
     
            polygons = data[gnrl.POLYGON]
            #self.draw_polygons_new_dt(frame, polygons)
            self.draw_dt_polygons_multiple_region(frame, polygons )

            people = data[gnrl.TRACKED_OBJECTS]
            #self.draw_bboxes_tracker(frame, people)
            self.draw_bboxes_tracker_gender(frame, people)

            cv2.imshow(str(self.id), frame)
            cv2.waitKey(1)

    def write_custom_dt_multiple_region(self, frame, write_video, data=None): # custom made for dwell module for new gpu pipeline
     
            polygons = data[gnrl.POLYGON]
            #self.draw_polygons_new_dt(frame, polygons)
            self.draw_dt_polygons_multiple_region(frame, polygons )

            people = data[gnrl.TRACKED_OBJECTS]
            #self.draw_bboxes_tracker(frame, people)
            self.draw_bboxes_tracker_gender(frame, people)

            write_video.write(frame)

    def draw_dt_polygons_multiple_region(self, frame, polygons):
        polygons = polygons.get('dt')
        dwell_regions = self.extract_dwell_multiple_regions(polygons)
        for dwell in dwell_regions:
            #print("Dwell polygon: ", polygon)
            points = list(dwell.exterior.coords)[:-1]

            # Lower value means region is more transparent
            alpha = 0.1  #your transparency factor
            overlay = frame.copy()

            # green color for whole region
            cv2.fillPoly(overlay, np.int32([points]), (255,0,0))
            cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)  #Adding(blending) both images
    
    def extract_dwell_multiple_regions(self, dt_regions):
        dwell_regions = []

        for dt_region in dt_regions:
            cam = dt_region.get('cam')

            x_en = []
            y_en = []

            for i in cam:
                x_en.append(list(i.values())[0])
                y_en.append(list(i.values())[1])

            p_dt = Polygon(list(zip(x_en, y_en)))

            dwell_regions.append(p_dt)
        
        return dwell_regions

