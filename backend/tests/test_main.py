def test_read_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "message": "Founder Development Platform API"}

def test_create_user_profile(client):
    user_data = {
        "email": "test@example.com",
        "name": "Test User",
        "bio": "I am a test user",
        "skills": ["Python", "Testing"],
        "preferences": {"remote": True}
    }
    response = client.post("/users/profile", json=user_data)
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["name"] == "Test User"
    assert "Python" in data["skills"]

def test_company_signup(client):
    company_data = {
        "name": "Test Corp",
        "description": "A testing company",
        "website_url": "https://test.com",
        "email": "recruiter@test.com"
    }
    response = client.post("/companies/signup", json=company_data)
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "company_id" in data

def test_update_personal_space(client):
    # First create user
    client.post("/users/profile", json={
        "email": "space@example.com",
        "name": "Space User",
        "bio": "Bio",
        "skills": [],
        "preferences": {}
    })
    
    # Update space
    space_data = {
        "email": "space@example.com",
        "theme": "cyberpunk",
        "custom_content": "# Hello World"
    }
    response = client.post("/users/space/update", json=space_data)
    assert response.status_code == 200
    
    # Verify update via public endpoint
    response = client.get("/users/public/space@example.com")
    assert response.status_code == 200
    data = response.json()
    assert data["theme"] == "cyberpunk"
    assert data["custom_content"] == "# Hello World"

def test_match_generation(client):
    # Create Company
    client.post("/companies/signup", json={
        "name": "Python Corp",
        "description": "We need Python experts",
        "website_url": "https://python.com",
        "email": "hr@python.com"
    })
    
    # Create User
    client.post("/users/profile", json={
        "email": "pythonista@example.com",
        "name": "Pythonista",
        "bio": "I love Python",
        "skills": ["Python"],
        "preferences": {}
    })
    
    # Generate Matches
    response = client.post("/matches/generate?user_email=pythonista@example.com")
    assert response.status_code == 200
    
    # Check Matches
    response = client.get("/matches?user_email=pythonista@example.com")
    assert response.status_code == 200
    matches = response.json()
    assert len(matches) > 0
    assert matches[0]["company_name"] == "Python Corp"
    assert "Matches skill: Python" in matches[0]["reasoning"]
