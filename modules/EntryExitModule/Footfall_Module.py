from modules.AgeSurveillanceModule.Thresholding import Age_Thresholding_Module
from modules.EntryExitModule.Entry_Exit_Module_with_gender_and_age import Entry_Exit_Module 
from skill import Skill


class footfall_module(Skill):

    def __init__(self, stream_id):
        self.stream_id = stream_id
        #self.age_thresholding_module = Age_Thresholding_Module(self.stream_id)
        self.footfall_module = Entry_Exit_Module(self.stream_id)


    def apply(self):
        #self.age_thresholding_module.apply()
        self.footfall_module.apply()