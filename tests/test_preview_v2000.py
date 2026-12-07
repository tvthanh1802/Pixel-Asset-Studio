import unittest
from PIL import Image
from src.godot.preview import Sandbox,DIRECTIONS

def create():
    tiles=[Image.new("RGBA",(16,16),c) for c in ("green","brown")]
    frames=[Image.new("RGBA",(16,32),c) for c in ("red","blue")]*4
    spec={"category":"animation","fps":10,"cells":[{"animation":d,"frame":i,"duration":1} for d in DIRECTIONS for i in range(2)]}
    return Sandbox(tiles,[1],frames,spec,4,4)

class PreviewTest(unittest.TestCase):
    def test_collision_animation_and_draw(self):
        b=create();self.assertEqual(b.position,(2,2))
        b.paint(3,2,1);self.assertFalse(b.move("right"));self.assertEqual(b.position,(2,2))
        self.assertTrue(b.move("up"));self.assertEqual(b.position,(2,1))
        b.tick(100,True);self.assertEqual(b.frame,1)
        self.assertEqual(b.draw().getpixel((32,0)),(0,0,255,255))
        b.tick(50,False);self.assertEqual(b.frame,0)
        self.assertEqual(b.draw().size,(64,64))
    def test_layout_and_invalid(self):
        b=create()
        with self.assertRaises(ValueError):b.paint(2,2,1)
        with self.assertRaises(ValueError):b.load_layout([[0]*4]*4,[4,0])
        layout=[[0]*4 for _ in range(4)];layout[0][1]=1
        b.load_layout(layout,[0,0]);self.assertFalse(b.move("right"));self.assertFalse(b.move("up"))
        self.assertEqual(b.draw().size,(64,64))
