from helpers import form_token


def test_six_wrong_passwords(client):
    codes = []
    for attempt in range(6):
        data = {"csrf_token": form_token(client, "/signin"), "username": "benji", "password": "guess-" + str(attempt)}
        codes.append(client.post("/signin", data=data).status_code)
    assert codes == [400, 400, 400, 400, 400, 429]


def test_the_api_counts_requests(client):
    for attempt in range(60):
        assert client.get("/api/v1/notices/1").status_code == 200
    response = client.get("/api/v1/notices/1")
    assert response.status_code == 429
    assert response.get_json() == {"error": "Too many requests. This API answers 60 a minute for each address."}
    assert client.get("/").status_code == 200
