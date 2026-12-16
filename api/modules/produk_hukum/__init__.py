# api/modules/produk_hukum/__init__.py
from flask_restx import Namespace

ns = Namespace("produk-hukum", description="Buku register Keputusan Kepala Desa (A.2) & Peraturan di Desa (A.1)")

from . import endpoint  # noqa: E402,F401
