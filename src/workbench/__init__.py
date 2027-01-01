"""Unified workbench shell — a read-only view over the shared device inventory.

Shape 2 architecture: the shell reads the shared ``unified_inventory.json``
and shows device list / reconcile drift / module launch cards. NADI, Jalur
and Perch keep running independently and own their local files; the shell
never writes the shared file and never touches credentials (stage 3 is out
of scope).
"""

__version__ = "0.1.0"
