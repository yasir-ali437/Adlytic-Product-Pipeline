import numpy as np
from sklearn.cluster import KMeans
from enums import COLOR as cl, GENERAL as gnrl
from memory import Memory
from pathlib import Path
import os

class KMeans_height_threshold_computation():

    def __init__(self, stream_id):

        self.stream_id = stream_id
        self.memory = Memory.get_instance()
        self.data = self.memory.get_stream_data(stream_id)


    def entry_height_threshold(self, h, w):  
        
        ar = np.divide(h, w)
        
        for i in range(len(ar)):
            if ar[i] == 1:
                h = np.delete(h, i)
                w = np.delete(w, i)
                
        D = np.column_stack((h, w))
        
        kmeans = KMeans(n_clusters=2, max_iter=300, n_init=100, tol=0.0001, random_state=50).fit(D)
        centroid_array = kmeans.cluster_centers_ 
        labels_array = kmeans.labels_
        

        if centroid_array[0][1] > centroid_array[1][1]: 
            
            for i in range(len(labels_array)):
                
                if labels_array[i] == 0:
                    labels_array[i] = 0
            
                elif labels_array[i] == 1:
                    labels_array[i] = 1
        else:
            
            for i in range(len(labels_array)):

                if labels_array[i] == 1:
                    labels_array[i] = 0

                elif labels_array[i] == 0:
                    labels_array[i] = 1

        adults_h = np.array([])
        kids_h = np.array([])
        
        for i in range(len(labels_array)):
            
            if labels_array[i] == 0:
              adults_h = np.append(adults_h, h[i])

            elif labels_array[i] == 1:
              kids_h = np.append(kids_h, h[i])

        adult_mean_entry = np.mean(adults_h)
        kid_mean_entry = np.mean(kids_h)

        L_A_entry = len(adults_h)
        L_K_entry = len(kids_h)

        Thres_A_entry = (L_A_entry / (L_A_entry + L_K_entry))
        Thres_K_entry = (L_K_entry / (L_A_entry + L_K_entry))

        thres_entry = (Thres_A_entry * adult_mean_entry) + (Thres_K_entry  * kid_mean_entry) 

        if Path('./threshold_files/age_height_thresholds.npy').is_file():
            old_data = np.load('./threshold_files/age_height_thresholds.npy')
            new_data = np.append(old_data, thres_entry)
  
            if len(new_data) > 50:
                new_data = new_data[-50:]

            os.remove('./threshold_files/age_height_thresholds.npy')
            np.save('./threshold_files/age_height_thresholds.npy', new_data)

        else:
            np.save('./threshold_files/age_height_thresholds.npy', np.array([thres_entry]))