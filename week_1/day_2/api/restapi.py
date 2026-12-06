import requests

def get_api_data(id):
    # url = f"https://jsonplaceholder.typicode.com/posts/{id}"
    url = f"http://127.0.0.1:8001/invoices/"

    response = requests.get(url=url)
    return response.json()

if __name__ == "__main__":
    resultJSON = get_api_data(1)
    print(resultJSON)