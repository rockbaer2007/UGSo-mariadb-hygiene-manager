"""Check the fixed live-test boundary without network or production data."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('single_row',Path(__file__).resolve().parents[1]/'scripts/single-row-live-test.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class SingleRowTests(unittest.TestCase):
    def test_binary_context_bytes_round_trip_without_loss(self):
        raw=b'id\tcontext_id_bin\n48063804\t\xfc\x81binary\n'
        rows=module.decode_rows(raw)
        self.assertEqual(rows[1][0],'48063804')
        self.assertEqual(rows[1][1].encode('utf-8',errors='surrogateescape'),b'\xfc\x81binary')

    def test_exact_payload_and_count_only_mode(self):
        data=module.payload(False)
        self.assertEqual(data['max_zeilen'],1)
        self.assertEqual(data['namen'],['sensor.fake_wecker'])
        self.assertEqual(data['tabelle'],'statistics_short_term')
        self.assertFalse(data['alle']);self.assertFalse(data['mit_meta'])
        self.assertTrue(module.payload(True)['nur_zaehlen'])
        self.assertFalse(data['nur_zaehlen'])

    def test_only_exact_candidate_can_disappear(self):
        before={'short_term_old':[['id'],['48063804'],['48064782']],
                'metadata':[['id'],['2425']],'long_term_old':[], 'states_old':[],'neighbours':[]}
        after={**before,'short_term_old':[['id'],['48064782']]}
        module.verify_delta(before,after)
        with self.assertRaises(AssertionError):module.verify_delta(before,{**after,'short_term_old':[['id']]})
        with self.assertRaises(AssertionError):module.verify_delta(before,{**after,'metadata':[]})

    def test_refuses_unrelated_endpoint(self):
        with self.assertRaises(ValueError):module.request('/core/api/services/recorder/purge',{})
