"""The org engine: survey a project, design a chart, hire roles.

Nothing here writes yet. `survey` reads a project and returns measured facts; the
later items (`design`, `audit`, `hire`) build on it. Keeping the package separate
from `owf.bridge` matters: the bridge adopts a Claude tree, the audit creates an org
for any tree, and the two must not grow a shared write path.
"""
