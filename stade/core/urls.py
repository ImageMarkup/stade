from django.shortcuts import get_object_or_404
from django.urls import path, register_converter
from django.views.generic import RedirectView, TemplateView

from stade.core import views
from stade.core.models import Challenge


class ChallengeFromSlugConverter:
    regex = '[0-9a-z-]+'

    def to_python(self, value: str) -> Challenge:
        return get_object_or_404(Challenge, slug=value)

    def to_url(self, value: str) -> str:
        return value


register_converter(ChallengeFromSlugConverter, 'challenge_slug')


urlpatterns = [
    path('', TemplateView.as_view(template_name='index.html'), name='index'),
    path('task/<int:task_id>/', views.task_detail, name='task-detail'),
    path('submission/<int:submission_id>/', views.submission_detail, name='submission-detail'),
    path('submission/<int:submission_id>/score/', views.submission_score, name='submission-score'),
    path('submissions/<int:task_id>/<int:team_id>/', views.submission_list, name='submission-list'),
    path('team-invite/accept/', views.accept_invitation, name='accept-invitation'),
    # wizard
    path('create-team/<int:task>/', views.create_team, name='create-team'),
    path(
        'create-approach/<int:task_id>/<int:team_id>/',
        views.create_approach,
        name='create-approach',
    ),
    path('create-submission/<int:approach_id>/', views.create_submission, name='create-submission'),
    path('create-invitation/<int:team_id>/', views.create_invitation, name='create-invitation'),
    path(
        'team/create/<int:challenge_id>/',
        views.create_team_standalone,
        name='create-team-standalone',
    ),
    path('edit-team/<int:team_id>/', views.edit_team, name='edit-team'),
    path('edit-approach/<int:approach_id>/', views.edit_approach, name='edit-approach'),
    path('staff/dashboard/', views.dashboard, name='staff-dashboard'),
    path(
        'staff/request-submission-bundle/<int:task_id>/',
        views.request_submission_bundle,
        name='request-submission-bundle',
    ),
    path('data/', TemplateView.as_view(template_name='data/base.html'), name='data'),
    # The load balancer doesn't support redirecting to URL fragments, so these live here.
    path('data/2020/', RedirectView.as_view(url='/data/#2020', permanent=True)),
    path('data/2024/', RedirectView.as_view(url='/data/#2024', permanent=True)),
    path('stats/', views.stats, name='stats'),
    path('challenges/', views.challenges, name='challenges'),
    path('leaderboards/<challenge_slug:challenge>/', views.leaderboard_page, name='leaderboards'),
    path('landing/<challenge_slug:challenge>/', views.challenge_landing, name='challenge-landing'),
    path(
        'landing/<challenge_slug:challenge>/<int:task_id>/', views.task_landing, name='task-landing'
    ),
    path(
        'terms-of-use/',
        TemplateView.as_view(template_name='terms-of-use.html'),
        name='terms-of-use',
    ),
]

handler500 = views.handler500
