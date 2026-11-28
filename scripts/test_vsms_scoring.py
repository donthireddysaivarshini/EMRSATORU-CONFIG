"""test_vsms_scoring.py - Regression and arithmetic tests for VSMS scoring.

Validates all 12 tests specified in the clinical specification:
1. User example (0-1y: 10 yes * 0.7 = 7.0)
2. Different multiplier (2-3y: 6 yes * 1.2 = 7.2)
3. Sum across groups (7 + 5.6 + 7.2 = 19.8)
4. All No responses (all 0, total 0)
5. Maximum group scores across all 13 bands
6. All items Yes (total 155.3)
7. Boundary and mapping checks (items 1-89 exact partition)
8. Partial assessment / unanswered / not assessed
9. Editing and recalculation consistency
10. Precision checks
"""

import unittest
from vsms_scoring import VSMS_AGE_RANGES, ITEM_TO_RANGE_MAP, calculate_vsms_scores, calculate_sq, interpret_sq


class TestVsmsScoring(unittest.TestCase):

    def test_01_user_example(self):
        """Test 1: Given 10 Yes responses in items 1-17, remaining No -> score 7.0."""
        responses = {i: 'no' for i in range(1, 90)}
        for i in range(1, 11):  # items 1 to 10
            responses[i] = 'yes'
        res = calculate_vsms_scores(responses)
        r0 = res['ranges'][0]
        self.assertEqual(r0['id'], 'y0_1')
        self.assertEqual(r0['label'], '0–1 year')
        self.assertEqual(r0['qualifying_yes_count'], 10)
        self.assertEqual(r0['multiplier'], 0.7)
        self.assertAlmostEqual(r0['score'], 7.0, places=4)
        self.assertAlmostEqual(res['total_social_age'], 7.0, places=4)
        self.assertTrue(res['is_complete'])

    def test_02_different_multiplier(self):
        """Test 2: Given 6 Yes responses in items 35-44 (multiplier 1.2) -> score 7.2."""
        responses = {i: 'no' for i in range(1, 90)}
        for i in range(35, 41):  # 6 items: 35, 36, 37, 38, 39, 40
            responses[i] = 'yes'
        res = calculate_vsms_scores(responses)
        r2 = res['ranges'][2]
        self.assertEqual(r2['id'], 'y2_3')
        self.assertEqual(r2['label'], '2–3 years')
        self.assertEqual(r2['qualifying_yes_count'], 6)
        self.assertEqual(r2['multiplier'], 1.2)
        self.assertAlmostEqual(r2['score'], 7.2, places=4)
        self.assertAlmostEqual(res['total_social_age'], 7.2, places=4)

    def test_03_sum_across_groups(self):
        """Test 3: Sum across groups: 10 in 1-17 (7) + 8 in 18-34 (5.6) + 6 in 35-44 (7.2) = 19.8."""
        responses = {i: 'no' for i in range(1, 90)}
        # Group 0-1y: 10 yes
        for i in range(1, 11):
            responses[i] = 'yes'
        # Group 1-2y: 8 yes
        for i in range(18, 26):
            responses[i] = 'yes'
        # Group 2-3y: 6 yes
        for i in range(35, 41):
            responses[i] = 'yes'

        res = calculate_vsms_scores(responses)
        self.assertAlmostEqual(res['ranges'][0]['score'], 7.0, places=4)
        self.assertAlmostEqual(res['ranges'][1]['score'], 5.6, places=4)
        self.assertAlmostEqual(res['ranges'][2]['score'], 7.2, places=4)
        self.assertAlmostEqual(res['total_social_age'], 19.8, places=4)

    def test_04_no_responses(self):
        """Test 4: When every item is No, each range score and total must be 0."""
        responses = {i: 'no' for i in range(1, 90)}
        res = calculate_vsms_scores(responses)
        for r in res['ranges']:
            self.assertEqual(r['qualifying_yes_count'], 0)
            self.assertEqual(r['score'], 0.0)
        self.assertEqual(res['total_social_age'], 0.0)
        self.assertEqual(res['total_yes_items'], 0)
        self.assertEqual(res['total_no_items'], 89)
        self.assertEqual(res['total_not_assessed_items'], 0)
        self.assertTrue(res['is_complete'])

    def test_05_maximum_group_scores(self):
        """Test 5: Maximum possible score for each age range."""
        expected_max = [
            ('y0_1', 17, 0.7, 11.9),
            ('y1_2', 17, 0.7, 11.9),
            ('y2_3', 10, 1.2, 12.0),
            ('y3_4', 6, 2.0, 12.0),
            ('y4_5', 6, 2.0, 12.0),
            ('y5_6', 5, 2.4, 12.0),
            ('y6_7', 4, 3.0, 12.0),
            ('y7_8', 5, 2.4, 12.0),
            ('y8_9', 4, 3.0, 12.0),
            ('y9_10', 3, 4.0, 12.0),
            ('y10_11', 4, 3.0, 12.0),
            ('y11_12', 3, 4.0, 12.0),
            ('y12_15', 5, 2.5, 12.5),
        ]
        for band_id, count, mult, expected_score in expected_max:
            with self.subTest(band_id=band_id):
                # Mark only this band as all Yes
                r_cfg = next(b for b in VSMS_AGE_RANGES if b['id'] == band_id)
                responses = {i: 'no' for i in range(1, 90)}
                for i in range(r_cfg['start_item'], r_cfg['end_item'] + 1):
                    responses[i] = 'yes'
                res = calculate_vsms_scores(responses)
                actual_band = next(b for b in res['ranges'] if b['id'] == band_id)
                self.assertEqual(actual_band['qualifying_yes_count'], count)
                self.assertEqual(actual_band['multiplier'], mult)
                self.assertAlmostEqual(actual_band['score'], expected_score, places=4)

    def test_06_all_items_yes(self):
        """Test 6: All items Yes -> sum of maximums is exactly 156.3.
        Note: The prompt text listed '11.9 + 11.9 + 12*10 + 12.5 = 155.3',
        which arithmetically evaluates to exactly 156.3 (23.8 + 120 + 12.5 = 156.3)."""
        responses = {i: 'yes' for i in range(1, 90)}
        res = calculate_vsms_scores(responses)
        self.assertEqual(res['total_yes_items'], 89)
        self.assertAlmostEqual(res['total_social_age'], 156.3, places=4)

    def test_07_boundary_and_mapping_checks(self):
        """Test 7: Boundary items and complete partition coverage."""
        self.assertEqual(ITEM_TO_RANGE_MAP[1]['id'], 'y0_1')
        self.assertEqual(ITEM_TO_RANGE_MAP[17]['id'], 'y0_1')
        self.assertEqual(ITEM_TO_RANGE_MAP[18]['id'], 'y1_2')
        self.assertEqual(ITEM_TO_RANGE_MAP[34]['id'], 'y1_2')
        self.assertEqual(ITEM_TO_RANGE_MAP[35]['id'], 'y2_3')
        self.assertEqual(ITEM_TO_RANGE_MAP[44]['id'], 'y2_3')
        self.assertEqual(ITEM_TO_RANGE_MAP[45]['id'], 'y3_4')
        self.assertEqual(ITEM_TO_RANGE_MAP[50]['id'], 'y3_4')
        self.assertEqual(ITEM_TO_RANGE_MAP[51]['id'], 'y4_5')
        self.assertEqual(ITEM_TO_RANGE_MAP[89]['id'], 'y12_15')

        # Every item 1..89 mapped once and only once
        all_items = set()
        for r in VSMS_AGE_RANGES:
            band_items = list(range(r['start_item'], r['end_item'] + 1))
            self.assertEqual(len(band_items), r['expected_item_count'])
            for item in band_items:
                self.assertNotIn(item, all_items, f"Item {item} mapped more than once!")
                all_items.add(item)
        self.assertEqual(all_items, set(range(1, 90)))

    def test_08_partial_and_unanswered(self):
        """Test 8: Unanswered or not_assessed items are tracked and flag incomplete."""
        responses = {i: 'yes' for i in range(1, 20)}
        responses[20] = 'not_assessed'
        # 21-89 are left unanswered (missing)
        res = calculate_vsms_scores(responses)
        self.assertFalse(res['is_complete'])
        self.assertEqual(res['status'], 'incomplete')
        self.assertEqual(res['total_not_assessed_items'], 1)
        self.assertEqual(res['total_unanswered_items'], 69)

    def test_09_editing_and_recalculation(self):
        """Test 9: Changing an answer updates the correct range score and total."""
        responses = {i: 'no' for i in range(1, 90)}
        # Initially item 35 is no
        res1 = calculate_vsms_scores(responses)
        self.assertEqual(res1['ranges'][2]['score'], 0.0)
        self.assertEqual(res1['total_social_age'], 0.0)

        # Edit item 35 to yes
        responses[35] = 'yes'
        res2 = calculate_vsms_scores(responses)
        self.assertEqual(res2['ranges'][2]['qualifying_yes_count'], 1)
        self.assertAlmostEqual(res2['ranges'][2]['score'], 1.2, places=4)
        self.assertAlmostEqual(res2['total_social_age'], 1.2, places=4)

        # Edit item 1 to yes
        responses[1] = 'yes'
        res3 = calculate_vsms_scores(responses)
        self.assertAlmostEqual(res3['ranges'][0]['score'], 0.7, places=4)
        self.assertAlmostEqual(res3['ranges'][2]['score'], 1.2, places=4)
        self.assertAlmostEqual(res3['total_social_age'], 1.9, places=4)

    def test_10_sq_calculation_and_interpretation(self):
        """Test 10: SQ calculation formula and interpretations."""
        # 24 months CA, SA = 24.0 -> SQ = 100 -> Average
        sq = calculate_sq(24.0, 24.0)
        self.assertAlmostEqual(sq, 100.0)
        self.assertEqual(interpret_sq(round(sq)), 'Average')

        # Delay: CA = 40.0, SA = 20.0 -> SQ = 50 -> Social Developmental Delay
        sq_delay = calculate_sq(20.0, 40.0)
        self.assertAlmostEqual(sq_delay, 50.0)
        self.assertEqual(interpret_sq(round(sq_delay)), 'Social Developmental Delay')

        # Invalid age (0 months)
        self.assertIsNone(calculate_sq(10.0, 0.0))
        self.assertEqual(interpret_sq(None), 'Not interpretable (age = 0)')


if __name__ == '__main__':
    unittest.main()
