'''
This will contain the things being protected, basically what is the person trying to access 
'''

class Equipment():
    """
    this will contain all the details for equipments that are in the workshop
    every item will have a name and a minimum required level
    """

    def __init__(self,name,reqLevel):
        self.name = name
        self.__reqLevel = reqLevel

    def getReqLevel(self):
        return self.__reqLevel


class Consumable(Equipment):

    def __init__(self,name,reqLevel,qty):

        super().__init__(name,reqLevel)
        self.quantity = qty

    def takeEquipment(self):
        if(self.quantity <= 0):
            raise ValueError("Out of Stock")
        else:
            self.quantity -= 1

    def putEquipment(self):
        self.quantity += 1


class PowerTool(Equipment):

    def __init__(self,name,reqLevel):

        super().__init__(name,reqLevel)
        self.occupied = False
        self.holder = None

    def Left(self):
        self.occupied = False
        self.holder = None

    def Using(self,user):
        if(self.occupied):
            raise ValueError("Already Occupied")
        self.occupied = True
        self.holder = user.getCardId()


    