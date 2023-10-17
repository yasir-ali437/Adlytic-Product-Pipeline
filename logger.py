import logging

LOG_FORMAT = '[%(asctime)s]-%(process)s-[%(name)s-->%(funcName)s]-%(levelname)s-%(message)s'
# TODO Add the Rotation Hnadler to overwrite the old logs after certain threshold
logging.basicConfig(filename="adlytic.log", filemode="a", format=LOG_FORMAT, level=logging.INFO)

def log(className):
    return logging.getLogger(className)
