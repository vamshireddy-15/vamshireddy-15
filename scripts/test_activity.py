import unittest
from datetime import date,timedelta
import xml.etree.ElementTree as ET
from activity import Calendar, stats, snake
class Tests(unittest.TestCase):
    def test_parse(self):
        p=Calendar()
        start=date(2025,12,28)
        for i in range(369):
            d=start+timedelta(days=i)
            n=i%4
            p.feed(f'<td id="c{i}" data-date="{d}" data-level="{n}"></td><tool-tip for="c{i}">{n if n else "No"} contributions on day.</tool-tip>')
        records=p.results()
        self.assertEqual(len(records),369)
        self.assertEqual(sum(n for n,_ in records.values()),sum(i%4 for i in range(369)))
        self.assertEqual(records[start],(0,0))
    def test_incomplete_rejected(self):
        with self.assertRaises(ValueError): Calendar().results()
    def test_svg(self):
        base=date(2025,12,28)
        records={base+timedelta(days=i):(i%4,i%4) for i in range(369)}
        self.assertIn('Longest streak',stats(records))
        self.assertIn('animateMotion',snake(records))
        self.assertIn('attributeName="opacity"',snake(records))
        self.assertIn('prefers-reduced-motion',snake(records))
        for s in (stats(records),snake(records)): ET.fromstring(s)
    def test_zero_contributions(self):
        records={date(2026,1,1)+timedelta(days=i):(0,0) for i in range(365)}
        ET.fromstring(snake(records))
        self.assertIn('>0</text>',stats(records))
