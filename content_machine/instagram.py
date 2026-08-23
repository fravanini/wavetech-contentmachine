"""Meta Graph API — upload images and publish carousel posts to Instagram."""

import time
import httpx

GRAPH_BASE = "https://graph.facebook.com/v21.0"


def upload_image(image_path: str, account_id: str, access_token: str) -> str:
    """
    Uploads one image to Instagram as an unpublished container.
    Returns the container_id.
    """
    with open(image_path, "rb") as f:
        resp = httpx.post(
            f"{GRAPH_BASE}/{account_id}/media",
            params={"access_token": access_token},
            files={"image": (image_path, f, "image/png")},
            data={"is_carousel_item": "true"},
            timeout=60,
        )
    resp.raise_for_status()
    return resp.json()["id"]


def create_carousel_container(
    children_ids: list[str],
    caption: str,
    account_id: str,
    access_token: str,
) -> str:
    """Creates a carousel media container. Returns container_id."""
    resp = httpx.post(
        f"{GRAPH_BASE}/{account_id}/media",
        params={"access_token": access_token},
        data={
            "media_type": "CAROUSEL",
            "children": ",".join(children_ids),
            "caption": caption,
        },
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def wait_for_container(container_id: str, access_token: str, max_wait: int = 120) -> bool:
    """Polls until the container status is FINISHED. Returns True on success."""
    for _ in range(max_wait // 5):
        resp = httpx.get(
            f"{GRAPH_BASE}/{container_id}",
            params={"fields": "status_code", "access_token": access_token},
            timeout=30,
        )
        status = resp.json().get("status_code", "")
        if status == "FINISHED":
            return True
        if status == "ERROR":
            raise RuntimeError(f"Container {container_id} failed: {resp.json()}")
        time.sleep(5)
    return False


def publish_carousel(container_id: str, account_id: str, access_token: str) -> str:
    """Publishes the carousel. Returns the media_id of the published post."""
    resp = httpx.post(
        f"{GRAPH_BASE}/{account_id}/media_publish",
        params={"access_token": access_token},
        data={"creation_id": container_id},
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()["id"]


def post_carousel(
    image_paths: list[str],
    caption: str,
    account_id: str,
    access_token: str,
) -> str:
    """
    Full pipeline: upload all images, create carousel container, publish.
    Returns the published media_id.
    """
    print("[instagram] uploading slides…")
    child_ids = [upload_image(p, account_id, access_token) for p in image_paths]

    print("[instagram] creating carousel container…")
    container_id = create_carousel_container(child_ids, caption, account_id, access_token)

    print("[instagram] waiting for processing…")
    if not wait_for_container(container_id, access_token):
        raise TimeoutError("Carousel container did not finish processing in time.")

    print("[instagram] publishing…")
    media_id = publish_carousel(container_id, account_id, access_token)
    print(f"[instagram] published: {media_id}")
    return media_id
