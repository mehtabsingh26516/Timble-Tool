from datetime import datetime
import json
from User import Trainee, CertifiedTechnician, Admin

class AccessController:

    def __init__(self):
        self.UserList = []
        self.LogList = []

    def find(self,Id):
        for user in self.UserList:
            if (user.checkRawId(Id)):
                return user

        return None
    
    def addUser(self,user):
        self.UserList.append(user)

    def tap(self, rawId, accessPoint ,supRawid = None):
        foundUser = self.find(rawId)
        sup = None

        if (foundUser == None):
            result = "Denied"
        else:
            result = foundUser.AuthorizeAccess(accessPoint.getReqLevel())
            if(result == "Waiting" and supRawid != None):
                sup = self.find(supRawid)
                if(sup != None and sup.getLevel() >= 2):
                    result = "Granted"
                else:
                    result = "Denied"

        userName = None
        if foundUser != None:
            userName = foundUser.name

        supName = None
        if sup != None:
            supName = sup.name

        entry = {
            "User": userName,
            "AccessPoint": accessPoint.getReqLevel(),
            "Time": str(datetime.now()),
            "Result": result,
            "Supervisor": supName,
        }
        self.LogList.append(entry)

        return result

    def userToJson(self,user):

        return {
            "Name" : user.name,
            "Id" : user.getCardId(),
            "Level" : user.getLevel()
        }

    def saveData(self, filename):

        UserListForJson = []

        for user in self.UserList:
            UserListForJson.append(self.userToJson(user))

        data = {"user": UserListForJson, "logs": self.LogList}
        with open(filename,"w") as f:
            json.dump(data,f)

    def loadData(self, filename):

        with open(filename) as f:
            loader = json.load(f)

        self.UserList = []
        self.LogList = loader["logs"]

        for u in loader["user"]:
            level = u["Level"]

            if level == 1:
                newUser = Trainee(u["Name"],u["Id"],True)
            elif level == 2:
                newUser = CertifiedTechnician(u["Name"],u["Id"],True)
            elif level == 3:
                newUser = Admin(u["Name"],u["Id"],True)
            else:
                raise ValueError("Unknown level in file")

            self.addUser(newUser)