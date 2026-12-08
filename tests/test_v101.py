import unittest
from src.ui.navigation import normalize,search_commands,VERSION

class TestNavigation(unittest.TestCase):
    def test_search(self):
        commands=[("Kiểm tra dự án","Xuất game",None),("Báo cáo sản xuất","Kế hoạch",None),("Asset Library","Xử lý",None)]
        self.assertEqual(normalize("Đã duyệt"),"da duyet")
        self.assertEqual(search_commands(commands,"kiem tra xuat"),commands[:1])
        self.assertEqual(search_commands(commands,"baO cao"),commands[1:2])
        self.assertEqual(search_commands(commands,""),commands)
        self.assertEqual(search_commands(commands,"unknown"),[])
        self.assertEqual(VERSION,"V7200.0 RC")
