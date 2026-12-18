"""Small POST client. Run in a second terminal while the API is running."""
import json
from urllib.request import Request, urlopen

state, message = {}, ''
while True:
    body = json.dumps({'state': state, 'message': message}).encode()
    request = Request('http://127.0.0.1:8000/chat', data=body, headers={'Content-Type': 'application/json'}, method='POST')
    with urlopen(request) as response:
        turn = json.load(response)
    print(turn['message'])
    if turn.get('explanation'):
        print(turn['explanation'])
    if turn['status'] == 'complete':
        break
    state, message = turn['state'], input('คุณ: ')
