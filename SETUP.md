# Profile maintenance

The README uses local compact SVG assets. The GitHub Actions workflow refreshes the publicly visible contribution calendar daily at 01:17 UTC and can also be run manually. It requires no personal access token or external stats service. It validates the calendar before modifying the committed images, and commits only when data changes. The calendar includes contributions, not solely commits, matching the public GitHub calendar, including the partial first and last weeks. Private contribution counts are included only where GitHub exposes them publicly.

Run `python -m unittest discover -s scripts -p "test_*.py"` and `python scripts/activity.py` locally. The animated snake follows a continuous route and clears squares when it reaches them; reduced-motion preferences show the static calendar.
