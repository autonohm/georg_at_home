from georg_task_manager.tasks.Speak import Speak
from georg_task_manager.tasks.Listen import Listen
from georg_task_manager.tasks.Listen import extract_name
from georg_task_manager.tasks.Remember import Remember



def get_mission():
    print("[MISSION] Greeting started")

    ask_name = Listen()
    ask_favorite_drink = Listen()
    name = None
    favorite_drink = None
   
    def store_name(state):
        nonlocal name
        name = extract_name(ask_name.text)
        print(f"[MISSION] Name stored: {name}")

    def store_favorite_drink(state):
        nonlocal favorite_drink
        favorite_drink = str(ask_favorite_drink.text)
        print(f"[MISSION] Favorite drink stored: {favorite_drink}")

    return [
        Speak("Hi, my name is Georg."),
        Speak("What's your name?"),
        ask_name,
        Remember(store_name),
        Speak(lambda state: f"Nice to meet you { name or ''}!"),
        Speak(lambda state: f"{ name or ''}, what's your favorite drink?"),
        ask_favorite_drink,
        Remember(store_favorite_drink),
        Speak(lambda state: f"All right, { favorite_drink or ''} is a good choice"),
        Speak(lambda state: f"{ name or ''}, please follow me to the living room."),
    ]