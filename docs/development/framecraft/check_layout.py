"""Public contract for AP 01.01-01.05. Run with Python 3, without -O."""
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(sys.argv.pop(1) if len(sys.argv)>1 else 'src'))
import frameCraftUI as ui


class LayoutContract(unittest.TestCase):
    def test_strips(self):
        layout = ui.Layout(320, 200, padding=8)
        self.assertEqual(layout.top(28), (8, 8, 304, 28))
        self.assertEqual(layout.bottom(32), (8, 160, 304, 32))
        self.assertEqual(layout.right("25%"), (236, 36, 76, 124))
        self.assertEqual(layout.left("50%"), (8, 36, 114, 124))
        self.assertEqual(layout.remaining(), (122, 36, 114, 124))

    def test_cells(self):
        rect = (2, 3, 104, 20)
        self.assertEqual(ui.Row(rect, 3, gap=2),
                         [(2,3,34,20), (38,3,33,20), (73,3,33,20)])
        self.assertEqual(ui.Column(rect, 2, gap=2, weights=[1,2]),
                         [(2,3,104,6), (2,11,104,12)])
        self.assertEqual(ui.Inset(rect, 3), (5,6,98,14))
        self.assertEqual(ui.Anchor(rect, 10, 8, 'bottomright'), (96,15,10,8))
        self.assertEqual(ui.Wrap(rect, 3, 50, 8, gap=2),
                         [(2,3,51,8),(55,3,51,8),(2,13,51,8)])
        self.assertRaises(ValueError, ui.Wrap, rect, 3, 50, 10, 2)
        self.assertRaises(ValueError, ui.Row, rect, 0)
        self.assertEqual(ui.Row((0,0,2,1),3,9), [(0,0,0,1),(1,0,0,1),(2,0,0,1)])

    def test_world(self):
        view = ui.Viewport((10,20,300,200), (-10,-5,20,10))
        self.assertEqual(view.content, (10,45,300,150))
        self.assertEqual(view.to_screen(0,0), (160,120))
        self.assertTrue(view.contains(10,45))
        self.assertFalse(view.contains(10,44))
        self.assertFalse(view.contains(310,120))
        self.assertFalse(view.contains(160,195))

    def test_formats(self):
        for w,h in [(320,200),(640,480),(960,600),(1280,720),(600,800)]:
            layout = ui.Layout(w,h,padding=8)
            self.assertEqual(layout.is_portrait(), h>w)
            layout.top(28)
            layout.bottom(32)
            n = 2 if h>w else 4
            cells = ui.Grid(layout.top(80 if h>w else 40), n, 4//n, gap=4)
            self.assertEqual(len(cells),4)
            self.assertEqual(cells[0][:2],(8,36))
            self.assertEqual(cells[-1][0]+cells[-1][2],w-8)
            self.assertEqual(cells[-1][1]+cells[-1][3],116 if h>w else 76)
            view = ui.Viewport(ui.Inset(layout.remaining(),4),(-10,-5,20,10))
            x,y = view.to_world(*view.to_screen(3.125,-2.75))
            self.assertAlmostEqual(x,3.125)
            self.assertAlmostEqual(y,-2.75)


if __name__ == '__main__':
    unittest.main()
