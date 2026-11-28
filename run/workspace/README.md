# workspace/

Drop ROS 2 packages here to build and run them alongside the sim, e.g. the
`lab_controllers` folder from
https://github.com/apCarleton/diffGamesCapstone2026/tree/main/src/lab_controllers

    workspace/
      lab_controllers/      <- the whole folder, with package.xml directly inside
        package.xml
        setup.py
        config/robots.yaml
        lab_controllers/...

Docker mounts this folder into the container at /ws/src and builds it on
every "docker compose up", on top of the sim built into the image. Run it with docker compose exec, e.g.

    docker compose exec sim teleop
    docker compose exec sim ros-env ros2 run lab_controllers wander

Everything in here except this README is ignored by git, so edit and commit
lab_controllers in its own repo and copy it in again to update.
