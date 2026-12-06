import requests

def get_api_data(id):
    url = f"https://jsonplaceholder.typicode.com/posts/{id}"
    response = requests.get(url=url)
    return response.json()

if __name__ == "__main__":
    resultJSON = get_api_data(1)
    print(resultJSON['title'])