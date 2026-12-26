"""Original behavior of the posts endpoint."""


def get_posts(posts, query):
    return 200, {"items": posts, "total": len(posts)}
