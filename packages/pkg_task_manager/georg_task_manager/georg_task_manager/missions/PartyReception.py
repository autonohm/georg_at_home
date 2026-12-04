from georg_task_manager.tasks.Speak import Speak
from georg_task_manager.tasks.Listen import Listen
from georg_task_manager.tasks.Listen import extract_name
from georg_task_manager.tasks.StartFaceTracking import StartFaceTracking
from georg_task_manager.tasks.StopFaceTracking import StopFaceTracking
from georg_task_manager.tasks.StartObjectDetection import StartObjectDetection
from georg_task_manager.tasks.StopObjectDetection import StopObjectDetection
from georg_task_manager.tasks.priority import TaskPriority
from georg_task_manager.tasks.Remember import Remember
from georg_task_manager.tasks.DescribeScene import DescribeScene
from georg_task_manager.tasks.FaceFollow import FaceFollow
from georg_task_manager.tasks.GestureOfferCloseHand import GestureOfferCloseHand
from georg_task_manager.tasks.GreetPerson import GestureGreetPerson
from georg_task_manager.tasks.GoRest import GestureGoRest
from georg_task_manager.tasks.LookAt import GestureLookAt
from georg_task_manager.tasks.OfferHand import GestureOfferHand
from georg_task_manager.tasks.OpenHand import GestureOpenHand
from georg_task_manager.tasks.CloseHand import GestureCloseHand
from georg_task_manager.tasks.PointTo import GesturePointTo
from georg_task_manager.tasks.Wait import Wait
from georg_task_manager.tasks.If import If

import subprocess

def get_mission():
    print("[MISSION] Qualification started")

    # MISSION_ID=7 ros2 run georg_task_manager task_manager

    ask_name = Listen()
    ask_favorite_drink = Listen()
    ask_bag = Listen()
    favorite_drink = None
    guest_has_bag = None
    name = None

    def store_name(state):
        nonlocal name
        name = extract_name(ask_name.text)
        print(f"[MISSION] Name stored: {name}")

    def store_favorite_drink(state):
        nonlocal favorite_drink
        favorite_drink = str(ask_favorite_drink.text)
        print(f"[MISSION] Favorite drink stored: {favorite_drink}")

    def store_guest_has_bag(state):
        nonlocal guest_has_bag
        guest_has_bag = str(ask_bag.text)
        print(f"[MISSION] Guest has bag stored: {guest_has_bag}")

    return [

        # start vision models
        StartObjectDetection(priority=TaskPriority.HIGH),
        StartFaceTracking(priority=TaskPriority.MID),

        # listen to doorbell

        # start looking at person
        # FaceFollow(),

        GestureLookAt(
            vx = 1000,
            vy = 0,
            vz = 200,       
            priority = TaskPriority.LOW                 
        ),

        GestureGoRest(
            pib_mode = "arms_down",
            priority = TaskPriority.LOW
        ),

        GestureOpenHand(
            pib_side = "left",
            priority = TaskPriority.LOW
        ),

        GestureOpenHand(
            pib_side = "right",
            priority = TaskPriority.LOW
        ),

        # introduce yourself
        Speak("Hi, my name is Georg."),

        # wave to person
        GestureGreetPerson(
            vx = 1000,
            vy = 0,
            vz = 200,
            pib_side = "right",
            pib_mode = "wave",
            priority = TaskPriority.LOW
        ),

        GestureGoRest(
            pib_mode = "arms_down",
            priority = TaskPriority.LOW
        ),
    
        Speak("What's your name?"),
        ask_name,
        Remember(store_name),
        Speak(lambda state: f"Nice to meet you { name or ''}, you are welcome!"),
        Speak(lambda state: f"{ name or ''}, what's your favorite drink?"),
        ask_favorite_drink,
        Remember(store_favorite_drink),
        Speak(lambda state: f"All right, { favorite_drink or ''} is a good choice"),

        # answer to person with name, ask to take bag
        Speak("Do you have a bag with you?"),
        ask_bag,
        Remember(store_guest_has_bag),

        Speak(lambda state: f" i understood  {guest_has_bag or ''}"),

        #If(lambda state: str(guest_has_bag).strip("!?. ").lower() is "yes",
        If(lambda state: str(guest_has_bag).find("yes") is not None,
            then = [
                GestureOfferHand(
                    pib_side = "left",
                    pib_mode = "horizontal_hand",
                    priority = TaskPriority.LOW
                ),
        
                Speak("Okay, i will take your bag. \
                    Please put it in my hand and \
                    i will close my hand after 5 seconds."
                ),

                Wait(
                    wait_time = 5.0,
                    priority = TaskPriority.LOW
                ),

                GestureCloseHand(
                    pib_side = "left",
                    priority = TaskPriority.LOW
                ),

                Wait(
                    wait_time = 2.0,
                    priority = TaskPriority.LOW
                ),
            ],
            otherwise = [
                Speak("Okay."),
            ]
        ),
            
        GestureGoRest(
            pib_mode = "arms_down",
            priority = TaskPriority.LOW
        ),

        # ask guest to follow pib to living room
        #Speak(lambda state: f"{ name or ''}, please follow me to the living room."),

        # stop looking at person

        # navigate to living room
        #Speak("Debug: Please imagine I am navigating to the living room"),
        
        # start looking at person

        # introduce guest to host, ask/tell host to take the bag
        #Speak(lambda state: f"May I introduce { name or ''}, favorite drink is { favorite_drink or ''}"),

        GestureLookAt(
            vx = 1000,
            vy = -800,
            vz = -200,       
            priority = TaskPriority.LOW                 
        ),

        GesturePointTo(
            vx = 1000,
            vy = -500,
            vz = -200,
            pib_side = "right",
            pib_mode = "bent_arm",
            pib_hand = "open_hand",
            priority = TaskPriority.LOW  
        ),

        # Show guest an empty chair
        Speak(lambda state: f"{ name or ''}, please come in. To my right is the living room. Please take a free seat and make your self at home."),

        Wait(
            wait_time = 2.0,
            priority = TaskPriority.LOW  
        ),

        GestureLookAt(
            vx = 1000,
            vy = 0,
            vz = 200,       
            priority = TaskPriority.LOW                 
        ),

        GestureGoRest(
            pib_mode = "arms_down",
            priority = TaskPriority.LOW
        ),

        # listen to host about where to find objects

        # stop looking at person

        # look at objects and describe scene
        #DescribeScene(),
        #Speak(lambda state: state.scene_description),

        # tell guest, which objects are there

        # point at objects?/grasp an object?

        # start looking at person
        
        # listen to guest (who wants to leave again)

        # ask guest to follow him guiding him to the door

        # stop looking at person 

        # navigate to door

        # start looking at person

        # wave goodbye

        # say goodbye

        # stop all tasks

        # stop vision models
        StopFaceTracking(priority=TaskPriority.MID),
        StopObjectDetection(priority=TaskPriority.HIGH),
    ]