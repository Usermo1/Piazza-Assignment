Blog API

A simple blog API, it currently uses FastAPI, SQLAlchemy, and SQLite. The application supports user registration, authentication, post creation, topics, reactions, and comments. It also supports posts expiry, filtering posts by topics and status(live or expired), and by most active ranking based on number of reactions. SQLite is used for persistent data storage where the database file is piazza.db. Users, posts, topics, reactions and comments are retained after restarting the application.

    Dependencies:
        fastapi==0.141.1
        uvicorn==0.52.4
        sqlalchemy==2.0.55
        pwdlib[argon2]==0.3.1
        PyJWT==2.15.1
        email-validator==2.3.0
        pytest==9.1.1
        httpx==0.28.1

    Setup:
        Create a virtual environment: 
            python -m venv .venv
            .\venv\Scripts\Activate.ps1

        Install requirements:
            python -m pip install -r requirements.txt

        Before starting the app, generate a secret:
            python -c "import secrets; print(secrets.token_hex(32))"

        Copy the result into an environment variable in the terminal.
            $env:JWT_SECRET = "paste-the-generated-value-here"

        Run the app:
            uvicorn main:app --reload
        
        Stop the application using Ctrl+C

        Run the seed script to populate the topics:
            python seed.py

        This populates the topics: Politics, Health, Sport, Tech

        The restart the application:
            uvicorn main:app --reload

    Testing:
        Open the endpoint browser:
            http://127.0.0.1:8000/docs

            Try the GET/health endpoint, this returns 200 OK

        Additionaly, opening:
            http://127.0.0.1:8000/health
            This will display 200 OK

        Automated tests can now be ran using:
            python -m pytest -q
            This should result in 32 passed

        