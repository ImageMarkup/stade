from django.db.models import F, Window
from django.db.models.functions import RowNumber

from stade.core.models import Approach, Submission


def leaderboard_submissions():
    # The submissions which count towards leaderboards, and whose scores are therefore public
    # once their task's scores are published.
    return Submission.objects.filter(
        status=Submission.Status.SUCCEEDED,
        creator__is_active=True,
    ).exclude(approach__review_state=Approach.ReviewState.REJECTED)


def _latest_submission_per_approach(task_id):
    return (
        leaderboard_submissions()
        .filter(approach__task_id=task_id)
        .annotate(
            rn=Window(RowNumber(), partition_by=F('approach_id'), order_by=F('created').desc())
        )
        .filter(rn=1)
        # Submission.Meta.ordering would otherwise add a pointless ORDER BY to the subquery
        .order_by()
    )


def submissions_by_approach(task_id):
    return _latest_submission_per_approach(task_id).values_list('id', flat=True)


def submissions_by_team(task_id):
    # The team window must only rank the per-approach winners, so it has to run over a subquery
    # rather than being a second annotation on the same queryset.
    return (
        Submission.objects.filter(id__in=_latest_submission_per_approach(task_id).values('id'))
        .annotate(
            tn=Window(
                RowNumber(),
                partition_by=F('approach__team_id'),
                order_by=F('overall_score').desc(),
            )
        )
        .filter(tn=1)
        .order_by()
        .values_list('id', flat=True)
    )
