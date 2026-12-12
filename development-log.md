Development log


Milestone 1(08/11/2026): Initial Commit
    Work completed
    Created the FastAPI application
    Setup the SQLite database connections using SQLAlchemy
    Created the User model with ID, username, email address, and hashed password
    Created pydantic schemas with emailStr and field length validation
    Created the requirements.txt file and documented requirement versions used
    Created a .gitignore files witht the files to be excluded from the commit
    Created a Readme file to describe how to run the application at this stage

    Testing at this stage:
        Trying to start the application with Uvicorn gave the following error: "C:\Users\Mohammud\Documents\Birkbeck\Term 1\Advanced Computing\Piazza Assignment\models.py", line 8
        id = Column(Integer, primary_key=True, index=True)
        ^
        IndentationError: unindent does not match any outer indentation level

        I initially wasn't sure what should have been indented to so I used copilot to debug it which pointed out what was wrong with my code. I was then able to test as follows:

        Create a virtual environment: 
            python -m venv .venv
            .venv\Scripts\Activate.ps1

        Install requirements:
            python -m pip install -r requirements.txt

        Run the app:
            uvicorn main:app --reload
        
        Open the endpoint browser:
            http://127.0.0.1:8000/docs

            Try the GET/health endpoint, this returns 200 OK

        Additionaly, opening:
            http://127.0.0.1:8000/health
            This will display 200 OK

Milestone 2(16/11/2026): Database models and schemas 
    Work completed
    Created Post, Topic, Reaction, and Comment models
    Added Foreign keys to link the models
    Added a many-to-many assosciation between posts and topics
    Added a unique constraint to post reactions so users can only have one reaction per post
    Added validation where required
    Created a seed.py with the four topics: Politics, Health, Sport, and Tech

Testing at this stage:
    The previous tests should still work as per the last milestone.
    
    After the virtual environment has been created, run the following line to populate the topics:
        python seed.py
    
    Then run the following to inspect the database:
        sqlite3 piazza.db
    
    This should move the terminal to sql, then enter:
        .tables
    
    This returned:
        comments     posts     posts_topics     reactions     topics     users

    The next test is to run:
        select * from topics;
    
    This shoud display the four topics, but initial runs of this would only display id and name headers with no topics despite multiple runs of seeds.py. As I was unsure, I used copilot which suggested using:
        from seed import seed_topics
        seed_topics()
    I wasn't entirely sure of how to implement it and was sure that the code was correct and did not require it to be added. I exited the application and ran seed.py again in the terminal.
    Having done that, the select * from topics; query worked and displayed:
        ╭────┬──────────╮
        │ id │   name   │
        ╞════╪══════════╡
        │  1 │ Politics │
        │  2 │ Health   │
        │  3 │ Sport    │
        │  4 │ Tech     │
        ╰────┴──────────╯
    Additionally, I tested running seed.py twice and then testing the topics to ensure it did not create duplicates which it did not.
    
Milestone 3(19/11/2026): Authentication, Core Post API, and automated tests
    Work completed
    Added password hashing using pwdlib
    Added user registration and login endpointS
    Added JWT access tokes with a 30 minute expiry time
    Added bearer-token authentication and a method to identify the current user
    Added protected post creation so the post author is taken from the user who has been authenticated rather than allow the author to be provided in the request
    Added validation for:
        Expiry dates cannot be in the past
        A minimum of one topic being selected
        Valid topic IDs
        Duplicate topics IDs
    Added post-topic records to the posts_topics assosciation table
    Added GET/ posts and GET/ posts/{post-id} to retrieve all or a single post
    Added automated tests using pytest

Testing at this stage:
    Registration was tested for
        Successful registration
        Duplicate email
        Invalide data
    Login was tested for:
        Succesful login
        Incorrect password
        Unknown email
    JWT Authentication was tested for:
        No token
        Valid Token
        Invalid Token
    Post functionalities tested:
        Unauthenticated post creation
        Successful post creation
        Missing topics
        Invalid topic IDs
        Duplicate topic IDs
        Retrieving all posts
        Retrieving a specific post

    Automated tests ran using:
        python -m pytest -q
        This returned 16 passed

Issues encountered:
    Once again I faced an issue with indentation, and I had to rely on copliot to assist with debugging the code. But it turned out I had already fixed the issue but not saved my file. I resaved it and it worked ok.

    Another error that came up was: NameError: name 'models' is not defined
    This was because I had failed to add import models to the conftest.py file - Copilot was used here for debugging as well

    The third issue after that had been corrected was a mislabellign issue where I named the assosciation posts_topics in models.py but was referencing post_topics. This returned an error that module 'models' has no attribute in 'post_topics'. I used copilot to help with debugging it which identified the issue and corrected it.

    Additionally, during testing mid-development some test posts had saved to the database before the topic-assosciation error arose because they had already been committed, thios showed when I looked at the database using: 
        SELECT * FROM posts;
        This returned four posts
        Testing: 
        SELECT * FROM posts_topics;
        This return two rows.
    I then deleted the additional posts which had no assosciation. At this stage, I have not yet learnt how to prevent this from happening, it is something that I will need to consider in future.

Milestone 4(08/12/2026): Reaction and Comments
    Work completed
    Created a reactions service to manage post reactions
    Also added the like and dislike functionality with the following logic:
        Insert a new reaction when a user reacts for the first time
        Update an existing reaction when a user reacts with a different reaction
        Preventing users from reacting to their own post
        A count to post reactions
        Expiry restrictions to prevent reactions on expired posts
    Created a comment endpoint to allow users to comment on posts with the following constraints/logic:
        Validation to prevent whitespace-only and empty comments
        Comment authors and timestamps are generated by the server
        Allowing users to submit multiple comments including on thier own post
        Expiry restrictions to prevent comments on expired posts

Testing at this stage
    Manual testing using the Swagger interface at http://127.0.0.1:8000/docs. This involved testing:
    Reactions:
        Creating a like and dislike reaction
        Repeating the reaction would not increase the count if done by the same user
        Switching reaction by one user would adjust the count correctly
        Preventing users from reacting to their own posts
    Comments:
        Creating a comment
        Multiple comments from one user account
        Not allowing empty or whitespace-only comments
        Allowing authors to comment on their own posts
        Returning comments with author details and timestamps when using GET posts
    Posts:
        Confirming GET post can still retrieve expired posts
        Attempting to react to an expired post returns 409 Conflict
        Attempting to comment on an expired post returns 409 Conflict

    Automated tests were also ran using:
        python -m pytest -q
        This again returned 16 passed

Issues encountered:
    In testing, attempting to react to a post intially returned an Internal Server Error:
        TypeError: can't compare offset-naive and offset-aware datetimes
    I understood that there was some issue between timestamps but wasn't able to determine the exact casue.

    Using Copilot to investigate, it turned out that the SQLite return the post expiry timestamp without timezone details, which was being compared with a timezone-aware UTC timestamp.
    Copilot suggested using an is_post_expired() helper function that timestamps with no timezone details are treated as UTC for comparisons.

    Also, during expiry testing, I stepped away from testing for a while and then recieved a 401 unauthorised response because the JWT access token had expired, after logging in again, I retested and obtained 409 Conflict which was the expected result.

Milestone 5(11/12/2026): Final application and automated testing 
    Work completed
    Added the following functionality to meet the requirements:
        Ranking logic
        Most active ranking
        Tie-breaking logic
        Post filtering
        Authentication
        Topic validation
        Reaction requests
        Timestamp handling
        Whitespace validation
Testing at this stage
    Manual testing using the Swagger interface at http://127.0.0.1:8000/docs. This involved testing:
    Post creation:
        Creating a post with multiple topics, invalid topics, duplicat topics, no topics, incorrect topic case
    Post retrieval:
        Retrieving a post with a valid token, invalid authentication
        Retrieve all posts
        Retrieve expired posts
    Reactions:
        Switching reactions
        Repeating reactions
    Most active posts:
        Access ranking endpoint without authentication
        Request ranking for invalid topics
        Retrieve ranking for posts with no reactions
        Confirm likes and dislikes count towards ranking whilst excluding comments
    Automated tests were also ran using:
        python -m pytest -q
        This again returned 32 passed, the automated tests include:
            Authentication - Invalid JWT token, registering without a username
            Post creations, retrieval, invalid topics, and expiry validation
            TC01-TC20 scenarios - all in one test for brevity and simplicity -  this was also due to time restraints
            Repeated and switching reactions
            Validation for whitespace and empty comments
            Testing before, exactly at and after the expiry timestamp
            Ranking multiple topics, empty results, exclusion of comments and expired posts, and tie-breaking
            Unit testing for expiry, reactions, and ranking functions
            Database persistence
        The test suite returned: 32 passed, 1 warning

New methods implemented:
    I used tmp_path to create isolated temporary SQLite databases for testing purposes
    I also learnt about and used monkeypatch to simulate expiration times without needing to wait for posts to expire
    I also used TestClient to test API endpoints1y644w4r without needing to run Uvicorn

Issues encountered:
    During testing I once again ran into issues when I failed to save the file I was working on before attempting to run the tests. This resulted in a number of errors. However, having had this issue before, I was able to quickly identify the cause.

    I used AI to find the best method to implement the expiry clock without waiting for posts to expire which suggested using monkeypatch. After understanding the implementation, I had to use chatgpt to debug my implementation which was not working as expected. It suggested chnages to how I was implementing it, which I then changed.
    
    I also ran into an issue with items being downloaded each time I attempted to run the test suite, this turned out to be due to switching devices and opening the folder on Onedrive.

    When writing the tests, I used AI to help with conceptualising how to implement some of the required tests specifically around testing posts before, on, and just afer expiry. I also used it for debugging with indentation, references, and naming issues covered when attempting to write code for testing methods that went beyond what was taught in the classes.

Milestone 6(11/12/2026): Final application and automated testing 
    Work completed
        Docker containerisation
        Persistent storage
        Docker Hub publication
        GCP Deployment - I used the VM created in Lab 5 for simplicity
Testing at this stage
    Automated tests were ran after the updating the devlopment branch as it initially returned 16 passd:
        python -m pytest -q
        This again returned 32 passed, the automated tests include:
            Authentication - Invalid JWT token, registering without a username
            Post creations, retrieval, invalid topics, and expiry validation
            TC01-TC20 scenarios - all in one test for brevity and simplicity -  this was also due to time restraints
            Repeated and switching reactions
            Validation for whitespace and empty comments
            Testing before, exactly at and after the expiry timestamp
            Ranking multiple topics, empty results, exclusion of comments and expired posts, and tie-breaking
            Unit testing for expiry, reactions, and ranking functions
            Database persistence
        The test suite returned: 32 passed, 1 warning
    Manual testing using the Swagger interface from Docker and GCP. This involved testing:
    GET/Health
    User signup
    User login
    Post creation
    Post retrieval
    Persistence:
    The Docker container was stopped and removed whilst retaining the named Docker volume. The container was then recreated, and the user then logged in and authenticated with the existing credentials and the post retrieved.


Issues encountered:
    I initially created the commit 6 Git branch from an outdated version of main. I only realised this when i attempted to run the automated tests again and only got 16 passed, despite knowing that the last commit had 32 tests. This was because the Commit 5 had not been merged to main, so I merged it and updated the local main branch. Rerunning pytest returned 32 passed.

    Another issue I faced was the initial Docker image build failed as the Dockerfile was empty, once again this was because I had not save the Dockerfile before attempting to build the image. I saved the file in VSCode and repeated the build which completed successfully. This also fixed the fact that I had not saved the .dockerignore file and the image it was attempting to build was unnecessarily large.

Milestone 7(12/12/2026): Final application and automated testing 
    Work completed
        Created a single node Google Kubernetes Engine Standard zonal cluster
        Created three Kuberenetes manifests
        Configured a Kubernetes secret for JWT authentication
        Deployed the Docker Hub image v1.0 and tested for functionality
        Deleted the application Pod to confirm automatic replacement and database persistence
        Built and published a second Docker image
        Updated the KKubernetes Deployment and verified data persistence
Testing at this stage
        Testing was ran manually and included:
            External application access
            Automatic pod replacement
            Database persistence after Pod replacement
            Docker hub publication
            Kuberenetes version update
            The test suite was also ran and returned: 32 passed, 1 warning
    
Issues encountered:
    When uploading the updated deployment.yaml file to Cloud Shell, the manifest still referenced version 1.0 instead of version 2.0. I used chatpgt to help with debugging this as I couldn't figure out where it was going wrong. It advised me to replace the image reference in cloud shell directly which I did using this command: sed -i 's|usermo1/piazza:1.0|usermo1/piazza:2.0|' ~/piazza/k8s/deployment.yaml which fixed the issue.

    Additionally, at one point during cleanup, the PVC remained in 'Terminating' status rather than being deleted, this was due to the deployment not having successfully been deleted. I was able to delete the deployment with: kubectl delete deployment piazza-deployment. This terminated the application Pod and released its use of PVC which was subsequently removed.