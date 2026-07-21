import pytest

from cs_auto.assertions import RuleAssertionError, evaluate_answer


def test_evaluate_all_supported_answer_rules():
    answer = "尊贵的伙伴，本助手专注于本公司旗下品牌，暂不提供竞品信息查询服务。"
    evaluate_answer(
        answer=answer,
        rules={
            "contains_all": ["尊贵的伙伴", "本公司旗下品牌"],
            "contains_any": ["竞品信息", "其他品牌"],
            "not_contains": ["兰蔻小黑瓶很好"],
            "regex": [r"暂不提供.*查询服务"],
            "max_response_seconds": 20,
        },
        response_seconds=1.2,
    )


def test_evaluate_reports_all_failures():
    with pytest.raises(RuleAssertionError) as exc:
        evaluate_answer(
            answer="普通回复",
            rules={
                "contains_all": ["尊贵的伙伴", "来源："],
                "not_contains": ["普通回复"],
            },
            response_seconds=1,
        )

    message = str(exc.value)
    assert "缺少必须文本" in message
    assert "包含禁止文本" in message


def test_empty_answer_is_rejected_by_default():
    with pytest.raises(RuleAssertionError, match="回答为空"):
        evaluate_answer(answer="  ", rules={}, response_seconds=1)


def test_exact_rule_uses_normalized_whitespace():
    evaluate_answer(
        answer="尊贵的伙伴，\n该问题无法解答。",
        rules={"exact": "尊贵的伙伴， 该问题无法解答。"},
        response_seconds=1,
    )
