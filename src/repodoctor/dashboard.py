from collections import Counter

from jinja2 import Environment, PackageLoader, StrictUndefined

from . import CREDIT
from .models import Report, Severity
from .reports import location, notes
from .score import POINTS


def dashboard(report: Report) -> str:
    env = Environment(
        loader=PackageLoader("repodoctor"), autoescape=True, undefined=StrictUndefined
    )
    counts = Counter(f.severity for f in report.findings)
    return env.get_template("report.html").render(
        report=report,
        credit=CREDIT,
        levels=list(reversed(Severity)),
        counts=counts,
        location=location,
        points=POINTS,
        notes=notes(report),
    )
