import hashlib

class User():

    def __init__(self,name,ID,level,exist = False):

        self.name = name

        if(not exist):
            h = hashlib.new("SHA256")
            h.update(ID.encode())

            self.__Id = h.hexdigest()
        else:
            self.__Id = ID
        self.__level = level

    def getCardId(self):
        return self.__Id
    
    def getLevel(self):
        return self.__level

    def checkRawId(self,rawId):
        h = hashlib.new("SHA256")

        h.update(rawId.encode())
        rId = h.hexdigest()
        return self.__Id == rId
    
    

class Trainee(User):

    def __init__(self,name,ID,exist = False):
        super().__init__(name,ID,1,exist)

    def AuthorizeAccess(self,reqLevel):
        return "Waiting"

class CertifiedTechnician(User):

    def __init__(self,name,ID,exist = False):
        super().__init__(name,ID,2,exist)

    def AuthorizeAccess(self,reqLevel):
        lvl = self.getLevel()

        if(lvl >= reqLevel):
            return "Granted"
        else:
            return "Denied"

class Admin(User):

    def __init__(self,name,ID,exist = False):
        super().__init__(name,ID,3,exist)

    def AuthorizeAccess(self,reqLevel):
        return "Granted"



'''
this file contains the type of users that can access the equipment then it creates 3 types of user being trainee technician 
and admin each having different level of authority and access to the equipment will be granted based on authoruty level
'''