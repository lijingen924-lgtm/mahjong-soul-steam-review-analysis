import unittest

from fairness_v2 import detect


class FairnessTests(unittest.TestCase):
    def test_examples(self):
        cases = {
            "strict": [
                "系统控你的牌",
                "控你牌",
                "发牌姬纯针对",
                "我不相信随机发牌",
                "你说这是随机发牌我是不信的",
                "不充钱就不给好牌",
                "充钱更好胡牌",
                "系统故意恶调",
                "充钱就能赢牌",
                "有人说没控牌。但是我觉得系统控牌",
            ],
            "review": [
                "恶调没完没了",
                "猫粮快带着你的恶调麻将吃大份去吧",
                "每次升段就恶调",
                "别家立直自己马上进炮张",
                "有人说系统控牌",
                "氪金之后牌运很差",
            ],
            "none": [
                "我立直就放铳",
                "发牌员真垃圾",
                "我不认为系统控牌",
                "系统没有控牌",
                "系统没在控牌",
                "系统没有故意控牌",
                "我不信系统在控牌",
                "有人说系统控牌，我不信",
                "我不觉得牌山不随机",
                "没证据证明系统控牌",
                "好牌和充钱无关",
                "充值不影响胜率",
                "我自己控牌失误",
                "抽卡保底太贵了",
                "我不卸载只因为我充钱了",
                "牌山是随机的",
                "昨天输了一晚上",
                "规则允许做牌",
                "控牌是谣言，根本不存在",
                "",
                None,
            ],
        }
        for tier, examples in cases.items():
            for example in examples:
                with self.subTest(review=example):
                    self.assertEqual(detect(example).tier, tier)


if __name__ == "__main__":
    unittest.main()
