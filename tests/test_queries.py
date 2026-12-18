# -*- coding: utf-8 -*-
import unittest

from giants.queries import auto_queries, detect_profile


class DetectProfileTests(unittest.TestCase):
    def test_domains(self):
        self.assertEqual(detect_profile("我想做 3D 打印的取餐牌"), "hardware")
        self.assertEqual(detect_profile("用 ESP32 做一个自动喂猫器"), "hardware")
        self.assertEqual(detect_profile("帮人用 AI 记单词的小程序"), "ai")
        self.assertEqual(detect_profile("小红书博主涨粉选题"), "content")
        self.assertEqual(detect_profile("给 B2B 企业做 SaaS 报价工具"), "business")
        self.assertEqual(detect_profile("帮我做一个记账 App"), "software")
        self.assertEqual(detect_profile(""), "software")


class AutoQueriesTests(unittest.TestCase):
    def test_chinese_idea(self):
        qs = auto_queries("我想做一个帮人用 AI 记单词的小程序")
        self.assertEqual(qs[0], "记单词的小程序")
        self.assertIn("记单词的小程序 开源", qs)
        self.assertIn("记单词的小程序 平替", qs)
        self.assertIn("帮人用 AI 记单词的小程序", qs)
        self.assertEqual(len(qs), len(set(qs)))
        self.assertLessEqual(len(qs), 8)

    def test_english_idea(self):
        qs = auto_queries("A tool that tracks competitor pricing")
        self.assertEqual(qs[0], "tracks competitor pricing")
        self.assertIn("tracks competitor pricing alternative", qs)
        self.assertIn("tracks competitor pricing open source", qs)

    def test_leading_filler_is_skipped_for_core_term(self):
        qs = auto_queries("一个面向本地生活商家的 3D 打印取餐牌")
        self.assertEqual(qs[0], "打印取餐牌")

    def test_empty(self):
        self.assertEqual(auto_queries(""), [])
        self.assertEqual(auto_queries("   "), [])


if __name__ == "__main__":
    unittest.main()
