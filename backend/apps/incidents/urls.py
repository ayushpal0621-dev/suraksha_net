"""Student and staff report routes."""

from django.urls import path

from apps.incidents import views

urlpatterns = [
    path("reports/", views.ReportCollectionView.as_view(), name="report-collection"),
    path("reports/sync/", views.sync, name="report-sync"),
    path("reports/<str:ref>/status/", views.IncidentStatusView.as_view(), name="report-status"),
    path(
        "reports/<str:ref>/acknowledge/",
        views.IncidentAcknowledgeView.as_view(),
        name="report-acknowledge",
    ),
    path("reports/<str:ref>/accept/", views.IncidentAcceptView.as_view(), name="report-accept"),
    path("reports/<str:ref>/assign/", views.IncidentAssignView.as_view(), name="report-assign"),
    path(
        "reports/<str:ref>/severity/", views.IncidentSeverityView.as_view(), name="report-severity"
    ),
    path("reports/<str:ref>/notes/", views.IncidentNotesView.as_view(), name="report-notes"),
    path("reports/<str:ref>/flag/", views.IncidentFlagView.as_view(), name="report-flag"),
    path(
        "reports/<str:ref>/reissue-alert/",
        views.IncidentReissueView.as_view(),
        name="report-reissue-alert",
    ),
    path(
        "reports/<str:ref>/override-audience/",
        views.IncidentAudienceOverrideView.as_view(),
        name="report-override-audience",
    ),
    path("reports/<str:ref>/close/", views.IncidentCloseView.as_view(), name="report-close"),
    path("reports/<str:ref>/reopen/", views.IncidentReopenView.as_view(), name="report-reopen"),
    path("reports/<str:ref>/staff/", views.IncidentStaffView.as_view(), name="report-staff-detail"),
    path(
        "reports/<str:ref>/evidence/presign/",
        views.EvidencePresignView.as_view(),
        name="evidence-presign",
    ),
    path(
        "reports/<str:ref>/evidence/upload/",
        views.EvidenceUploadView.as_view(),
        name="evidence-local-upload",
    ),
    path(
        "reports/<str:ref>/evidence/confirm/",
        views.EvidenceConfirmView.as_view(),
        name="evidence-confirm",
    ),
    path("reports/<str:ref>/evidence/", views.EvidenceGetView.as_view(), name="evidence-get"),
    path(
        "reports/<str:ref>/evidence/local/",
        views.EvidenceLocalFileView.as_view(),
        name="evidence-local-file",
    ),
    path("reports/<str:ref>/", views.detail, name="report-detail"),
    path("responder/inbox/", views.ResponderInboxView.as_view(), name="responder-inbox"),
]
