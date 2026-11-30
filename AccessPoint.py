'''
AccessPoint is a place where the user can access the equipment, it will have a name and a required level to access it
it wont be child of equipment because it is not a piece of equipment but a place where the user can access the equipment
'''

class AccessPoint():

    def __init__(self,name,reqLevel):
        self.name = name
        self.__reqLevel = reqLevel

    def getReqLevel(self):
        return self.__reqLevel
