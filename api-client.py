import requests
import base64
import json
import sys
import aiohttp
import asyncio
import os
import time
from dotenv import load_dotenv

load_dotenv()
USER = os.getenv('ADMIN_USER')
PASSWORD = os.getenv('ADMIN_PASSWORD')
BACKEND_URL = os.getenv('OPERATIVE_URL')
FRONTEND_URL = os.getenv('ADMIN_URL')

try:
    encoded = base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
    headers = {
        'Authorization': f'Basic {encoded}',
        'Content-Type': 'application/json'
    }
    response = requests.post(f'{BACKEND_URL}/login', headers=headers, verify=False)
    cookies = response.cookies
    if 'localhost' in BACKEND_URL:
        for cookie in cookies:
            cookie.secure = False  # Asegura que la cookie se envíe en HTTP
except Exception as e:
    print(f'Error en el login: {e}')

def create_election(election_data):
    try:
        response = requests.post(f'{BACKEND_URL}/create-election', cookies=cookies, json=election_data, verify=False)
        if response.status_code != 201:
            raise Exception(response.text)

        return election_data["short_name"]
    except Exception as e:
        print(f'Error al crear la elección: {e}')
        exit(1)

def add_questions(election_name, questions):
    try:
        response = requests.post(f'{BACKEND_URL}/create-questions/{election_name}', 
            cookies=cookies,
            json={
                'question': questions
            },
            verify=False
        )
        if response.status_code != 200:
            raise Exception(response.text)
    except Exception as e:
        print(f'Error al agregar preguntas: {e}')
        return False
    
def add_trustee(election_name, trustees_data):
    try:
        for trustee in trustees_data:
            response = requests.post(f'{BACKEND_URL}/{election_name}/create-trustee', cookies=cookies, json=trustee, verify=False)
            if response.status_code != 200:
                raise Exception(response.text)
    except Exception as e:
        print(f'Error al agregar trustee: {e}')
        return False
    
async def add_voters(election_name, voters_file):
    try:
        data = aiohttp.FormData()
        data.add_field('file', 
                      open(voters_file, 'rb'),
                      filename=voters_file.split('/')[-1])
        
        async with aiohttp.ClientSession() as session:
            url = f"{BACKEND_URL}/{election_name}/upload-voters"
            async with session.post(url, cookies=cookies, data=data, ssl=False) as resp:
                if resp.status != 200:
                    raise Exception(await resp.text())
    except Exception as e:
        print(f'Error al agregar votantes: {e}')
        return False

def set_ready_for_key_generation(election_name):
    try:
        response = requests.post(f'{BACKEND_URL}/{election_name}/ready-key-generation', cookies=cookies, verify=False)
        if response.status_code != 200:
            raise Exception(response.json())
    except Exception as e:
        print(f'Error al establecer la elección como lista para la generación de claves: {e}')
        return False   

def start_election(election_name):
    try:
        response = requests.post(f'{BACKEND_URL}/{election_name}/start-election', cookies=cookies, verify=False)
        if response.status_code != 200:
            raise Exception(response.json())
    except Exception as e:
        print(f'Error al iniciar la elección: {e}')
        return False
    
def end_election(election_name):
    try:
        response = requests.post(f'{BACKEND_URL}/{election_name}/end-election', cookies=cookies, verify=False)
        if response.status_code != 200:
            raise Exception(response.json())
    except Exception as e:
        print(f'Error al cerrar la elección: {e}')
        return False
    
def compute_tally(election_name):
    try:
        response = requests.post(f'{BACKEND_URL}/{election_name}/compute-tally', cookies=cookies, verify=False)
        if response.status_code != 200:
            raise Exception(response)
    except Exception as e:
        print(f'Error al computar el conteo: {e}')
        return False
    
def release_results(election_name):
    try:
        response = requests.post(f'{BACKEND_URL}/{election_name}/results-release', cookies=cookies, verify=False)
        if response.status_code != 200:
            raise Exception(response)
        print(f'{FRONTEND_URL}/booth/{election_name}/public-info')
    except Exception as e:
        print(f'Error al liberar los resultados: {e}')
        return False
    
def delete_election(election_name):
    try:
        response = requests.delete(f'{BACKEND_URL}/delete-election/{election_name}', cookies=cookies, verify=False)
        if response.status_code != 200:
            raise Exception(response.json())
    except Exception as e:
        print(f'Error al eliminar la elección: {e}')
        return False
    
async def config_election(elections):

    for election in elections:
        election_name = create_election(election)
        add_questions(election_name, election['questions'])
        add_trustee(election_name, election['trustees'])
        voters_file = election['voters_file']
        if voters_file != "":
            await add_voters(election_name, voters_file)
        set_ready_for_key_generation(election_name)
        time.sleep(2)
        

def start_elections(elections):
    for election in elections:
        election_name = election['short_name']
        start_election(election_name)
        time.sleep(2)

def end_elections(elections):
    for election in elections:
        election_name = election['short_name']
        end_election(election_name)
        time.sleep(2)

def compute_tally_elections(elections):
    for election in elections:
        election_name = election['short_name']
        compute_tally(election_name)
        time.sleep(2)  # Espera para asegurar que el conteo se complete

def release_elections_results(elections):
    for election in elections:
        election_name = election['short_name']
        release_results(election_name)
        time.sleep(2)

def delete_elections(elections):
    for election in elections:
        election_name = election['short_name']
        delete_election(election_name)
        time.sleep(2)
       
async def main():
    try:
        operations = {
            'config': config_election,
            'start': start_elections,
            'end': end_elections,
            'tally': compute_tally_elections,
            'release': release_elections_results,
            'delete': delete_elections
        }

        if len(sys.argv) < 3:
            print('Usage: python api-script.py <elections_file> <operation>')
            sys.exit(1)

        operation = sys.argv[2]
        if operation not in operations:
            print(f'Non valid operation: {operation}')
            sys.exit(1)

        elections_file = sys.argv[1] if len(sys.argv) > 1 else None
        if elections_file:
            ELECTIONS_FILE = elections_file
            with open(ELECTIONS_FILE, 'r') as file:
                election_data = json.load(file)
                elections = election_data.get('elections', [])
        else:
            print('No se proporcionó un archivo de elecciones.')
            sys.exit(1)

        operation_func = operations[operation]
        if asyncio.iscoroutinefunction(operation_func):
            await operation_func(elections)
        else:
            operation_func(elections)

    except FileNotFoundError:
        print(f'No se encontró el archivo: {ELECTIONS_FILE}')
    except json.JSONDecodeError:
        print(f'Error al decodificar el archivo JSON: {ELECTIONS_FILE}')
    except Exception as e:
        print(f'Error en la ejecución: {e}')

if __name__ == '__main__':
    asyncio.run(main())
