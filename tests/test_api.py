def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["provider"] == "mock"


def test_index_page_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "OWNSTYLE" in response.text


def test_static_assets_are_served(client):
    assert client.get("/static/styles.css").status_code == 200
    assert client.get("/static/app.js").status_code == 200


def test_options_endpoint(client):
    options = client.get("/api/options").json()
    assert "work" in options["occasion"]
    assert "autumn" in options["season"]


def test_recommend_returns_valid_structure(client, valid_profile):
    response = client.post("/api/recommend", json=valid_profile)
    assert response.status_code == 200
    body = response.json()
    rec = body["recommendation"]
    assert body["provider"] == "mock"
    assert rec["style_name"]
    assert len(rec["outfits"]) == 3
    for outfit in rec["outfits"]:
        assert outfit["top"] and outfit["bottom"] and outfit["footwear"]
        assert outfit["why_it_works"]


def test_favorite_color_is_used(client, valid_profile):
    rec = client.post("/api/recommend", json=valid_profile).json()["recommendation"]
    assert all("olive" in outfit["colors"] for outfit in rec["outfits"])


def test_summer_has_no_outerwear(client, valid_profile):
    valid_profile["season"] = "summer"
    rec = client.post("/api/recommend", json=valid_profile).json()["recommendation"]
    assert all(outfit["outerwear"] is None for outfit in rec["outfits"])


def test_minimal_profile_is_accepted(client):
    minimal = {
        "age": 30, "gender": "male", "height_cm": 180, "occasion": "casual", "season": "spring",
    }
    assert client.post("/api/recommend", json=minimal).status_code == 200


def test_validation_rejects_bad_input(client, valid_profile):
    valid_profile["age"] = 5
    response = client.post("/api/recommend", json=valid_profile)
    assert response.status_code == 422


def test_validation_rejects_unknown_fields(client, valid_profile):
    valid_profile["admin"] = True
    assert client.post("/api/recommend", json=valid_profile).status_code == 422


def test_history_is_saved_newest_first(client, valid_profile):
    first = client.post("/api/recommend", json=valid_profile).json()["id"]
    second = client.post("/api/recommend", json=valid_profile).json()["id"]
    history = client.get("/api/history?limit=5").json()
    assert [item["id"] for item in history] == [second, first]
    assert history[0]["profile"]["occasion"] == "work"


def test_misconfigured_provider_returns_503(client, settings):
    settings.llm_provider = "api"
    settings.llm_api_key = ""
    response = client.post(
        "/api/recommend",
        json={"age": 30, "gender": "male", "height_cm": 180, "occasion": "casual", "season": "spring"},
    )
    assert response.status_code == 503
    assert "API" not in response.json()["detail"]  # no internal details leak
