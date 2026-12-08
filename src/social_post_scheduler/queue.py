"""In-memory multi-platform post scheduling queue."""

from __future__ import annotations

from datetime import datetime

from .models import Post, PostStatus, normalize_platform


class PostQueue:
    """Holds posts and offers create/read/update/delete plus time sorting.

    Posts without a scheduled time (drafts) sort after timed posts when
    ``sort_by_time`` is used, ordered by creation time among themselves.
    """

    def __init__(self) -> None:
        self._posts: dict[str, Post] = {}

    def __len__(self) -> int:
        return len(self._posts)

    def __contains__(self, post_id: str) -> bool:
        return post_id in self._posts

    def add(self, post: Post) -> Post:
        if post.id in self._posts:
            raise ValueError(f"duplicate post id {post.id!r}")
        self._posts[post.id] = post
        return post

    def create(
        self,
        platform: str,
        content: str,
        scheduled_at: datetime | None = None,
        status: PostStatus = PostStatus.DRAFT,
        hashtags: list[str] | None = None,
        link: str | None = None,
        post_id: str | None = None,
    ) -> Post:
        kwargs: dict = {}
        if post_id is not None:
            kwargs["id"] = post_id
        post = Post(
            platform=platform,
            content=content,
            scheduled_at=scheduled_at,
            status=status,
            hashtags=list(hashtags or []),
            link=link,
            **kwargs,
        )
        return self.add(post)

    def get(self, post_id: str) -> Post:
        try:
            return self._posts[post_id]
        except KeyError:
            raise KeyError(f"no post with id {post_id!r}") from None

    def remove(self, post_id: str) -> Post:
        try:
            return self._posts.pop(post_id)
        except KeyError:
            raise KeyError(f"no post with id {post_id!r}") from None

    def update_status(
        self,
        post_id: str,
        status: PostStatus,
        scheduled_at: datetime | None = None,
    ) -> Post:
        post = self.get(post_id)
        if isinstance(status, str):
            status = PostStatus(status.strip().lower())
        if scheduled_at is not None:
            post.scheduled_at = scheduled_at
        if status in (PostStatus.SCHEDULED, PostStatus.PUBLISHED):
            if post.scheduled_at is None:
                raise ValueError(
                    f"a {status.value} post requires scheduled_at"
                )
        post.status = status
        return post

    def reschedule(self, post_id: str, scheduled_at: datetime) -> Post:
        post = self.get(post_id)
        post.scheduled_at = scheduled_at
        if post.status is PostStatus.DRAFT:
            post.status = PostStatus.SCHEDULED
        return post

    @staticmethod
    def _sort_key(post: Post) -> tuple:
        # Timed posts first by scheduled time; untimed drafts last.
        if post.scheduled_at is not None:
            return (0, post.scheduled_at, post.created_at, post.id)
        return (1, post.created_at, post.created_at, post.id)

    def list_all(self, sort_by_time: bool = True) -> list[Post]:
        posts = list(self._posts.values())
        if sort_by_time:
            posts.sort(key=self._sort_key)
        return posts

    def list_by_platform(self, platform: str) -> list[Post]:
        key = normalize_platform(platform)
        return [p for p in self.list_all() if p.platform == key]

    def list_by_status(self, status: PostStatus) -> list[Post]:
        if isinstance(status, str):
            status = PostStatus(status.strip().lower())
        return [p for p in self.list_all() if p.status is status]

    def upcoming(self, after: datetime, limit: int | None = None) -> list[Post]:
        """Scheduled posts at or after ``after``, earliest first."""
        result = [
            p
            for p in self.list_all()
            if p.status is PostStatus.SCHEDULED
            and p.scheduled_at is not None
            and p.scheduled_at >= after
        ]
        if limit is not None:
            if limit < 0:
                raise ValueError("limit must not be negative")
            result = result[:limit]
        return result

    def counts_by_platform(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for post in self._posts.values():
            counts[post.platform] = counts.get(post.platform, 0) + 1
        return counts
