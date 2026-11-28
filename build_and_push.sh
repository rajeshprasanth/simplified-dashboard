#!/bin/bash
set -euo pipefail

# Values can be overridden, e.g. DOCKER_USERNAME=myuser TAG=v1 ./build_and_push.sh
DOCKER_USERNAME="${DOCKER_USERNAME:-rajeshprasanth}"
IMAGE_NAME="${IMAGE_NAME:-simplified-dashboard}"
TAG="${TAG:-latest}"
IMAGE="$DOCKER_USERNAME/$IMAGE_NAME:$TAG"

# Build the image
docker build -t "$IMAGE" .

# Log in to Docker Hub (DOCKER_PASSWORD can be piped in for non-interactive use)
if [[ -n "${DOCKER_PASSWORD:-}" ]]; then
    printf '%s' "$DOCKER_PASSWORD" | docker login -u "$DOCKER_USERNAME" --password-stdin
else
    docker login -u "$DOCKER_USERNAME"
fi

# Push the image to Docker Hub
docker push "$IMAGE"

echo "Image pushed to Docker Hub: $IMAGE"
