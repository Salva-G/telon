# Lo que el skin Telon no puede hacer solo: RunScript(script.telon,<módulo>[,<acción>…])
import sys
from importlib import import_module

if len(sys.argv) > 1 and sys.argv[1] in ('hero', 'catalog', 'mas', 'saga', 'first_run'):
    module = import_module('resources.lib.' + sys.argv[1])
    module.main(*([sys.argv[2:]] if sys.argv[1] == 'catalog' else []))
