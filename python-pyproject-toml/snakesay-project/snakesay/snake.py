SNAKE = r"""  \
   \    ___
    \  (o o)
        \_/ \
         λ \ \
           _\ \_
          (_____)_
         (________)=Oo°
"""


def bubble(message):
    bubble_length = len(message) + 2
    top_border = "_" * bubble_length
    bottom_border = "‾" * bubble_length
    return f"""
 {top_border}
( {message} )    
 {bottom_border}"""


def say(message):
    print(bubble(message.replace("s", "ss").replace("S", "SS")))
    print(SNAKE)
