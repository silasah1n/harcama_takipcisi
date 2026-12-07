"""
Harcama Takipçisi
Çalıştırmak için:  python main.py
"""

import sys

from veritabani import Veritabani


def main():
    try:
        from arayuz import Uygulama
    except ImportError:
        print("Tkinter bulunamadı. Python'u python.org'dan kurarken 'tcl/tk' seçeneğinin işaretli olduğundan emin ol.")
        sys.exit(1)

    db = Veritabani()
    try:
        Uygulama(db).calistir()
    finally:
        db.kapat()


if __name__ == "__main__":
    main()
