import json
from types import SimpleNamespace

import pytest

from studio.content_gen import generate_draft_content
from studio.models import Product


def _sample_product() -> Product:
    return Product(
        id="sp001",
        title="Đèn LED Treo Màn Hình Chống Chói Baseus",
        affiliate_url="https://shope.ee/sample",
        price_vnd="429000",
        category="Decor góc làm việc",
        notes="3 chế độ ánh sáng, không tốn chỗ trên bàn",
    )


class _FakeModelsAPI:
    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.calls = 0

    def generate_content(self, **kwargs):
        self.calls += 1
        nxt = self._responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return SimpleNamespace(text=nxt)


class _FakeClient:
    def __init__(self, responses: list[str | Exception]) -> None:
        self.models = _FakeModelsAPI(responses)


def _valid_payload() -> dict:
    return {
        "pin_title": "Đèn LED Treo Màn Hình Gọn Gàng",
        "pin_subtitle": "Bảo vệ mắt, nâng tầm góc làm việc tối giản",
        "pin_description": "Giải pháp chiếu sáng bàn làm việc không chói màn hình.",
        "blog_title": "Đánh Giá Đèn LED Treo Màn Hình Chống Chói Baseus",
        "blog_intro": "Một món đồ nhỏ nhưng thay đổi hoàn toàn trải nghiệm làm việc buổi tối.",
        "blog_bullets": [
            "Kẹp trực tiếp lên viền màn hình, không chiếm diện tích bàn",
            "3 mức nhiệt độ màu từ ấm đến trắng",
            "Ánh sáng bất đối xứng không hắt lên màn hình",
        ],
        "blog_verdict": "Đáng mua cho ai hay làm việc hoặc học khuya.",
        "hashtags": ["#decorgoclamviec", "#dogiadungthongminh", "#shopee"],
        "template_name": "pin_review.html",
    }


def test_generate_draft_content_parses_clean_json() -> None:
    client = _FakeClient([json.dumps(_valid_payload(), ensure_ascii=False)])
    draft = generate_draft_content(_sample_product(), api_key="fake", client=client)
    assert draft.pin_title == "Đèn LED Treo Màn Hình Gọn Gàng"
    assert draft.slug == "danh-gia-den-led-treo-man-hinh-chong-choi-baseus"
    assert len(draft.blog_bullets) == 3
    assert draft.template_name == "pin_review.html"


def test_generate_draft_content_strips_markdown_code_fences() -> None:
    wrapped = "```json\n" + json.dumps(_valid_payload(), ensure_ascii=False) + "\n```"
    client = _FakeClient([wrapped])
    draft = generate_draft_content(_sample_product(), api_key="fake", client=client)
    assert draft.blog_title == "Đánh Giá Đèn LED Treo Màn Hình Chống Chói Baseus"


def test_generate_draft_content_retries_on_transient_error() -> None:
    client = _FakeClient(
        [
            RuntimeError("429 Resource Exhausted"),
            json.dumps(_valid_payload(), ensure_ascii=False),
        ]
    )
    draft = generate_draft_content(
        _sample_product(),
        api_key="fake",
        client=client,
        retry_delay_seconds=0.0,
    )
    assert client.models.calls == 2
    assert draft.pin_title == "Đèn LED Treo Màn Hình Gọn Gàng"


def test_generate_draft_content_raises_on_missing_required_fields() -> None:
    incomplete = {"pin_title": "Thiếu nhiều trường"}
    client = _FakeClient([json.dumps(incomplete, ensure_ascii=False)])
    with pytest.raises(ValueError, match="Thiếu trường bắt buộc"):
        generate_draft_content(
            _sample_product(),
            api_key="fake",
            client=client,
            max_retries=1,
            retry_delay_seconds=0.0,
        )


def test_generate_draft_content_truncates_long_slug_and_normalizes_hashtags() -> None:
    payload = _valid_payload()
    payload["blog_title"] = (
        "Đánh Giá Chi Tiết Đèn LED Treo Màn Hình Chống Chói Bảo Vệ Mắt Baseus "
        "Giải Pháp Chiếu Sáng Tiết Kiệm Diện Tích Cho Góc Làm Việc Tối Giản"
    )
    payload["hashtags"] = ["#góc làm việc", "#ĐồGiaDụng", "decor nhà"]
    client = _FakeClient([json.dumps(payload, ensure_ascii=False)])
    draft = generate_draft_content(_sample_product(), api_key="fake", client=client)
    assert len(draft.slug) <= 60
    assert not draft.slug.endswith("-")
    assert draft.hashtags == ["#goclamviec", "#dogiadung", "#decornha"]
