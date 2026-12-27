PASSWORD = "nine-green-bottles-99"


def form_token(client, path):
    page = client.get(path).get_data(as_text=True)
    return page.split('name="csrf_token" type="hidden" value="')[1].split('"')[0]


def sign_in(client, username):
    data = {"csrf_token": form_token(client, "/signin"), "username": username, "password": PASSWORD}
    return client.post("/signin", data=data)
