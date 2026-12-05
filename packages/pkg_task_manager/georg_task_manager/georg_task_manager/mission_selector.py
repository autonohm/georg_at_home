#from georg_task_manager.missions.DigitalFestival import get_mission as DigitalFestival
#from georg_task_manager.missions.Test_Mapping import get_mission as TestMapping
from georg_task_manager.missions.Greeting import get_mission as Greeting
from georg_task_manager.missions.StartObjectFaceDetection import get_mission as StartObjectFaceDetection
from georg_task_manager.missions.StopObjectFaceDetection import get_mission as StopObjectFaceDetection
from georg_task_manager.missions.GreetPerson import get_mission as GreetPerson
from georg_task_manager.missions.PartyReception import get_mission as PartyReception
from georg_task_manager.missions.FaceTracking import get_mission as FaceTracking
from georg_task_manager.missions.Nav2_Test import get_mission as Nav2Test
from georg_task_manager.missions.DescribeScene import get_mission as DescribeScene
from georg_task_manager.missions.DescribeSceneGeorg import get_mission as DescribeSceneGeorg
from georg_task_manager.missions.StartTaskManager import get_mission as StartTaskManager

import os


def select_mission():
    mission_id = os.environ.get("MISSION_ID")

    if mission_id is None:
        print("\n==================================")
        print("         TASK MANAGER")
        print("==================================")
        print("1 - StartTaskManager")
        print("2 - Mapping Test")
        print("3 - Greeting")
        print("4 - Vision on")
        print("5 - Vision off")
        print("6 - Greet person V2")
        print("7 - Party Reception")
        print("8 - Face Tracking")
        print("9 - Nav2 Test")
        print("10 - Describe Scene")
        print("11 - Describe Scene (own model)")
        print("0 - Exit")

        mission_id = input("\nSelect Mission: ")

    if mission_id == "1":
        return StartTaskManager()

    elif mission_id == "2":
        return 0 #TestMapping()

    elif mission_id == "3":
        return Greeting() #say hello

    elif mission_id == "4":
        return StartObjectFaceDetection()

    elif mission_id == "5":
        return StopObjectFaceDetection()

    elif mission_id =="6":
        return GreetPerson() #wave
    
    elif mission_id =="7":
        return PartyReception() 

    elif mission_id =="8":
        return FaceTracking()

    elif mission_id == "9":
        return Nav2Test()
    
    elif mission_id == "10":
        return DescribeScene()

    elif mission_id == "11":
        return DescribeSceneGeorg()

    elif mission_id == "0":
        return None

    else:
        print("\nInvalid selection.\n")
