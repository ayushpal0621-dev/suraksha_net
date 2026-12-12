"""Report creation and offline sync throttles."""

from rest_framework.throttling import AnonRateThrottle, UserRateThrottle


class ReportCreateRateThrottle(UserRateThrottle):
    scope = "report_create"


class ReportHourlyRateThrottle(UserRateThrottle):
    scope = "report_hour"


class ReportSyncRateThrottle(UserRateThrottle):
    scope = "sync"


class ReportAnonymousRateThrottle(AnonRateThrottle):
    scope = "report_create"
