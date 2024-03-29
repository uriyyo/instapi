from __future__ import annotations

import shutil
from collections.abc import Iterable
from dataclasses import field
from pathlib import Path
from typing import IO, Union, cast
from urllib.parse import urlparse

import requests
from typing_extensions import Self

from ..types import StrDict
from ..utils import to_list
from .base import BaseModel
from .media import Media


class Candidate(BaseModel):
    """
    Represent a candidate for Resource
    """

    width: int
    height: int
    url: str = field(compare=False)

    class Config:
        dataclass_kwargs = {"order": True}  # noqa: RUF012

    @property
    def filename(self) -> Path:
        """
        Return the name of image/video

        :return: path to file
        """
        *_, filename = urlparse(self.url).path.split("/")
        return Path(filename)

    def content(self) -> IO[bytes]:
        """
        File-like object, which contains candidate content

        :return: candidate content
        """
        response = requests.get(self.url, stream=True)
        return cast(IO[bytes], response.raw)

    def download(
        self,
        directory: Path | None = None,
        filename: Path | str | None = None,
    ) -> None:
        """
        Download image/video

        :param directory: path for storage file
        :param filename: name of file, which will be downloaded
        :return: None
        """
        filename = filename or self.filename

        if directory:
            into = directory / filename
        else:
            into = Path(filename)

        with into.open(mode="wb") as f:
            shutil.copyfileobj(self.content(), f)


class Resource(BaseModel):
    """
    This class represents image or video, which contains in the post
    """

    candidates: tuple[Candidate, ...]

    def __post_init__(self) -> None:
        if not self.candidates:
            raise ValueError("Candidates can't be empty")

    @classmethod
    def create(cls, data: Iterable[StrDict]) -> Self:
        """
        Create Resource from iterable of candidates

        :param data: iterable of candidates
        :return: resources with given candidates
        """
        candidates = tuple(Candidate.create(c) for c in data)
        return cls(candidates)

    @property
    def best_candidate(self) -> Candidate:
        """
        Return the best available candidate for given resource

        :return: the best candidate
        """
        return max(self.candidates)  # type: ignore

    def download(
        self,
        directory: Path | None = None,
        filename: None | Path | str = None,
        candidate: Candidate | None = None,
    ) -> None:
        """
        Download image/video

        :param candidate: candidate to use or None
        :param directory: path for storage file
        :param filename: name of file, which will be downloaded
        :return: None
        """
        candidate = candidate or self.best_candidate
        candidate.download(directory, filename)

    @classmethod
    def create_resources(
        cls,
        resources_data: Iterable[StrDict],
        video: bool = True,
        image: bool = True,
    ) -> Iterable[Resources]:
        """
        Create a generator for iteration over images/videos, which contains in the resources_data

        :param resources_data: iterable with information about resources
        :param video: true - add videos, false - ignore videos
        :param image: true - add images, false - ignore images
        :return: generator with images/videos
        """
        for data in resources_data:
            if (video and cls.is_video_data(data)) or (image and cls.is_image_data(data)):
                resource = cls.from_data(data)

                if resource is not None:
                    yield resource

    @classmethod
    def from_data(
        cls,
        data: StrDict,
        video: bool = True,
        image: bool = True,
    ) -> Resources | None:
        """
        Create resource based on data fetched from api

        :param data: data from api
        :return: resource instance or None
        """
        if video and cls.is_video_data(data):
            return Video.create(data["video_versions"])
        if image and cls.is_image_data(data):
            return Image.create(data["image_versions2"]["candidates"])

        return None

    @staticmethod
    def is_video_data(data: StrDict) -> bool:
        """
        Check if given data contains information about video resource

        :param data: resource data
        :return: is given data contains information about video resource
        """
        return "video_versions" in data

    @staticmethod
    def is_image_data(data: StrDict) -> bool:
        """
        Check if given data contains information about image resource

        :param data: resource data
        :return: is given data contains information about image resource
        """
        return "image_versions2" in data


class Video(Resource):
    """
    This class represents video resource
    """

    def as_dict(self) -> StrDict:
        return {"video_versions": [c.as_dict() for c in self.candidates]}


class Image(Resource):
    """
    This class represents image resource
    """

    def as_dict(self) -> StrDict:
        return {"image_versions2": {"candidates": [c.as_dict() for c in self.candidates]}}

    def preview(self, candidate: Candidate | None = None) -> None:
        """
        Show preview of image

        :param candidate: candidate to preview or None
        :return: None
        """
        try:
            from PIL import Image as PILImage
        except ImportError:  # pragma: no cover
            raise RuntimeError("Inst-API is installed without pillow\npip install inst-api[pillow]") from None

        candidate = candidate or self.best_candidate

        img = PILImage.open(candidate.content())
        img.show()


class ResourceContainer(Media):
    """
    The class represents media with resources
    """

    def _resources(self) -> Iterable[StrDict]:
        """
        Return source of videos or images

        :return: source of videos or images
        """
        return [self._media_info()]

    def iter_resources(self, *, video: bool = True, image: bool = True) -> Iterable[Resources]:
        """
        Create generator for iteration over images/videos, which contains in the media

        :param video: true - add videos, false - ignore videos
        :param image: true - add images, false - ignore images
        :return: generator with images/videos
        """
        return Resource.create_resources(self._resources(), video=video, image=image)

    def resources(self, video: bool = True, image: bool = True, limit: int | None = None) -> list[Resources]:
        """
        Generate list of images/videos, which contains in the media

        :param video: true - add videos, false - ignore videos
        :param image: true - add images, false - ignore images
        :param limit: number of images/videos, which will be added to the list
        :return: list with images/videos
        """
        return to_list(self.iter_resources(video=video, image=image), limit=limit)

    def iter_videos(self) -> Iterable[Video]:
        """
        Create generator for iteration over videos, which contains in the media

        :return: generator with videos, which contains in the post
        """
        return cast(Iterable["Video"], self.iter_resources(video=True, image=False))

    def videos(self, limit: int | None = None) -> list[Video]:
        """
        Generate list of videos, which contains in the media

        :param limit: number of videos, which will be added to the list
        :return: list with videos
        """
        return to_list(self.iter_videos(), limit=limit)

    def iter_images(self) -> Iterable[Image]:
        """
        Create generator for iteration over images, which contains in the media

        :return: generator with images, which contains in the meia
        """
        return cast(Iterable["Image"], self.iter_resources(video=False, image=True))

    def images(self, limit: int | None = None) -> list[Image]:
        """
        Generate list of images, which contains in the media

        :param limit: number of images, which will be added to the list
        :return: list with images
        """
        return to_list(self.iter_images(), limit=limit)

    def image(self) -> Image | None:
        """
        Return the first image from media if it exists.

        :return: image or None
        """
        return next(iter(self.iter_images()), None)

    def video(self) -> Video | None:
        """
        Return the first video from media if it exists

        :return: video or None
        """
        return next(iter(self.iter_videos()), None)


Resources = Union[Image, Video]

__all__ = [
    "Candidate",
    "Resource",
    "Resources",
    "ResourceContainer",
    "Video",
    "Image",
]
