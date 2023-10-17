class Memory:
    __instance = None
    @staticmethod
    def get_instance():
        """ Static access method. """
        if Memory.__instance == None:
            Memory()
        return Memory.__instance

    def __init__(self):
        """ Virtually private constructor. """
        if Memory.__instance != None:
            raise Exception("This class is a singleton!")
        else:
            Memory.__instance = self
            self._data = dict()
   
    def __repr__(self):
        print('Print Memory...')
        return ''
    
    def initialize_stream_memory(self, stream_id, value):
        self._data[stream_id] = value
        return self._data[stream_id]
    def reset_stream_data(self, stream_id, key, value):
        self._data[stream_id][key] = value
        return self._data[stream_id]
     
    def get_stream_data(self, stream_id):
        return self._data[stream_id]
    
    def get_data(self):
        return self._data