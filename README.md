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
        
    Docker Containerisation and GCP deployment

    Docker is used to package the Piazza application and the dependencies assosciated with it into a portable image that can be ran on other devices without any issues. Dependencies are installed from the requirements.txt file and the Uvicorn port 8000 is used to run it.
        Requirements for this:
            Docker has to be installed and running
            Deployment environement: Ubuntu 24.04 LTS
        
        The build command:
            sudo docker build -t piazza:1.0 .

        Configuration
            JWT_SECRET is used for signing and validating authentication tokens and is supplied at runtime
            DATABASE_PATH is the SQLite database location
            piazza-data is created to provide persistent storage

        Configuration command:
            export JWT_SECRET=$(openssl rand -hex 32)
            sudo docker volume create piazza-data

        To run the Docker container:
            sudo docker run -d \
            --name piazza-container \
            -p 8000:8000 \
            -v piazza-data:/data \
            -e DATABASE_PATH=/data/piazza.db \
            -e JWT_SECRET="$JWT_SECRET" \
            piazza:1.0
        
        Database initialisation command(to populate the four topics):
            sudo docker exec piazza-container python seed.py

        Endpoint browser:
            http://localhost:8000/docs
            Try the GET/health endpoint, this returns 200 OK

        Additionaly, opening:
            http://localhost:8000/health
            This will display 200 OK

        The versioned image has been publsihed to Docker Hub to enable deployment without rebuilding the application
            https://hub.docker.com/r/usermo1/piazza
            SHA256 digest: sha256:0e275badfd3781ec60df87977ded8e3acf1bcfbe381d5682e8ac44beaee33ba5
        
        To download:
            sudo docker pull usermo1/piazza:1.0

        Google compute engine is used to host the containerised app, I used the lab 5 VM as it was already setup and had Docker installed. The VM was accessed through SSH. The published image on Docker Hub was used.

        Requirements(to reproduce the deployment):
            Google Cloud project
            Linux VM with Docker installed

        To download the image(including dependencies) from Docker Hub:
            sudo docker pull usermo1/piazza:1.0
        
        Configuring the deployment:
            export JWT_SECRET=$(openssl rand -hex 32)
            sudo docker volume create piazza-data
        
        Running the container:
            sudo docker run -d \
            --name piazza-container \
            -p 80:8000 \
            -v piazza-data:/data \
            -e DATABASE_PATH=/data/piazza.db \
            -e JWT_SECRET="$JWT_SECRET" \
            usermo1/piazza:1.0

        To initialise the database:
            sudo docker exec piazza-container python seed.py

        Endpoints to access the application:
            http://<EXTERNAL_IP>/docs
            http://<EXTERNAL_IP>/health
            Where External IP is found in Google Compute Engine console

        After testing, to stop the running application:
            sudo docker stop piazza-container
        
        To remove the container
            sudo docker rm piazza-container

    Kubernetes Deployment
        The application was deployed to Google Kubernetes Engine using a standard zonal cluster. As per requirements, only one instance of the app runs at a time and the recreate strategy is used so Kubernetes terminates the existing Pod before creating its replacement. This does result in a short period of downtime. However, the database is stored seperately from the application container on a Persistent Volume using PVC so that data remains.

        To connect to the GKE Cluster(cluster must already be created):
            gcloud container clusters get-credentials piazza-cluster --zone europe-west1-b
            kubectl get nodes
        
        Create the JWT Secret:
            export JWT_SECRET=$(openssl rand -hex 32)
            kubectl create secret generic piazza-secret --from-literal=JWT_SECRET="$JWT_SECRET"
            unset JWT_SECRET

        Deploy the application:
            kubectl apply -f k8s/pvc.yaml
            kubectl apply -f k8s/deployment.yaml
            kubectl apply -f k8s/service.yaml
            kubectl rollout status deployment/piazza-deployment
        
        Seed the topics:
            kubectl exec deployment/piazza-deployment -- python seed.py

        Verify and access the application:
            kubectl get pods
            kubectl get pvc
            kubectl get service piazza-service
        
        Once the external IP is assigned, the application can be accessed at:
            Swagger: http://<EXTERNAL_IP>/docs
            Health: http://<EXTERNAL_IP>/health - This should retunr 200 OK
        
        To update the app version:
            Before doing this, the image tag in the deployment.yaml file has to be changed to version 2.0
                kubectl apply -f k8s/deployment.yaml
                kubectl rollout status deployment/piazza-deployment
                kubectl get deployment piazza-deployment -o wide
        
        To cleanup after testing:
            kubectl delete service piazza-service
            kubectl delete deployment piazza-deployment
            kubectl delete pvc piazza-pvc   -This deletes the database
            kubectl delete secret piazza-secret
            gcloud container clusters delete piazza-cluster --zone europe-west1-b