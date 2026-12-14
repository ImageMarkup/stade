import json

import pytest

from stade.core.models import Approach, Submission


@pytest.fixture
def task_with_submissions(db, approach_factory, submission_factory, task_factory, team_factory):
    """
    Return a set of teams, approaches, and submissions to a task to exercise edge cases.

    Namely, this includes:
    - a team and approach with no submissions at all (t2)
    - an approach where the most recent submission has failed (t0_a0)
    - an approach where the most recent score is worse than a prior score (t1_a0)
    - a team with a better approach which has been rejected (t3)
    """
    task = task_factory(
        challenge__name='Test Challenge', name='Test Task', scores_published=True, hidden=False
    )

    teams = [
        team_factory(challenge=task.challenge),
        team_factory(challenge=task.challenge),
        team_factory(challenge=task.challenge),
        team_factory(challenge=task.challenge),
        team_factory(challenge=task.challenge, creator__is_active=False),
    ]

    t0_a0 = approach_factory(task=task, team=teams[0], name='approach_0')
    submission_factory(approach=t0_a0, status=Submission.Status.SUCCEEDED, overall_score=0.90)
    submission_factory(approach=t0_a0, status=Submission.Status.SUCCEEDED, overall_score=0.95)
    submission_factory(approach=t0_a0, status=Submission.Status.FAILED)

    t0_a1 = approach_factory(task=task, team=teams[0], name='approach_1')
    submission_factory(approach=t0_a1, status=Submission.Status.SUCCEEDED, overall_score=0.80)

    t1_a0 = approach_factory(
        task=task, team=teams[1], name='approach_0', review_state=Approach.ReviewState.ACCEPTED
    )
    submission_factory(approach=t1_a0, status=Submission.Status.SUCCEEDED, overall_score=0.82)
    submission_factory(approach=t1_a0, status=Submission.Status.SUCCEEDED, overall_score=0.78)

    t2_a0 = approach_factory(task=task, team=teams[2], name='approach_0')  # noqa
    # intentionally no associated submissions

    t3_a0 = approach_factory(
        task=task, team=teams[3], name='approach_0', review_state=Approach.ReviewState.REJECTED
    )
    submission_factory(approach=t3_a0, status=Submission.Status.SUCCEEDED, overall_score=1.0)

    t3_a1 = approach_factory(
        task=task, team=teams[3], name='approach_1', review_state=Approach.ReviewState.ACCEPTED
    )
    submission_factory(approach=t3_a1, status=Submission.Status.SUCCEEDED, overall_score=0.60)

    # test that inactive (banned) user submissions aren't included in the leaderboard
    t4_a0 = approach_factory(
        task=task, team=teams[4], name='approach_0', review_state=Approach.ReviewState.ACCEPTED
    )
    submission_factory(
        approach=t4_a0,
        status=Submission.Status.SUCCEEDED,
        overall_score=1.0,
        creator=teams[4].creator,
    )
    return task


@pytest.mark.django_db
def test_leaderboard_by_approach(task_with_submissions, client):
    resp = client.get(
        f'/leaderboards/{task_with_submissions.challenge.slug}/?task={task_with_submissions.id}&group_by=approach'  # noqa: E501
    )
    assert resp.status_code == 200

    # assert the by approach leaderboard looks like
    # team0 | approach0 | .95
    # team0 | approach1 | .80
    # team1 | approach1 | .78
    # team3 | approach1 | .60
    submissions = resp.context['submissions']
    first, second, third, fourth = submissions[:4]

    assert first['approach__team__name'] == 'team_0'
    assert first['approach__name'] == 'approach_0'
    assert first['overall_score'] == 0.95
    assert second['approach__team__name'] == 'team_0'
    assert second['approach__name'] == 'approach_1'
    assert second['overall_score'] == 0.80
    assert third['approach__team__name'] == 'team_1'
    assert third['approach__name'] == 'approach_0'
    assert third['overall_score'] == 0.78
    assert fourth['approach__team__name'] == 'team_3'
    assert fourth['approach__name'] == 'approach_1'
    assert fourth['overall_score'] == 0.60


@pytest.mark.django_db
def test_leaderboard_by_team(task_with_submissions, client):
    resp = client.get(
        f'/leaderboards/{task_with_submissions.challenge.slug}/?task={task_with_submissions.id}&group_by=team'  # noqa: E501
    )
    assert resp.status_code == 200

    # assert the by team leaderboard looks like
    # team4 | approach0 | .95
    # team5 | approach0 | .78
    # team7 | approach1 | .60
    submissions = resp.context['submissions']
    first, second, third = submissions[:3]

    assert first['approach__team__name'] == 'team_5'
    assert first['approach__name'] == 'approach_0'
    assert first['overall_score'] == 0.95
    assert second['approach__team__name'] == 'team_6'
    assert second['approach__name'] == 'approach_0'
    assert second['overall_score'] == 0.78
    assert third['approach__team__name'] == 'team_8'
    assert third['approach__name'] == 'approach_1'
    assert third['overall_score'] == 0.60


@pytest.mark.django_db
def test_leaderboard_invalid_task_falls_back_to_first_task(task_with_submissions, client):
    resp = client.get(
        f'/leaderboards/{task_with_submissions.challenge.slug}/?task=%27nvOpzp;%20AND%201=1'
    )
    assert resp.status_code == 200
    assert resp.context['active_task'] == task_with_submissions


@pytest.mark.django_db
def test_submission_score(client, task_factory, submission_factory, user_factory):
    task = task_factory(scores_published=True, hidden=False)
    visible_submission = submission_factory(approach__task=task, status=Submission.Status.SUCCEEDED)
    rejected_approach_submission = submission_factory(
        approach__task=task,
        approach__review_state=Approach.ReviewState.REJECTED,
        status=Submission.Status.SUCCEEDED,
    )
    failed_submission = submission_factory(approach__task=task, status=Submission.Status.FAILED)
    inactive_user_submission = submission_factory(
        approach__task=task, status=Submission.Status.SUCCEEDED, creator__is_active=False
    )
    unpublished_task_submission = submission_factory(
        approach__task__scores_published=False, status=Submission.Status.SUCCEEDED
    )
    hidden_task_submission = submission_factory(
        approach__task__scores_published=True,
        approach__task__hidden=True,
        status=Submission.Status.SUCCEEDED,
    )
    # Older submissions have scores stored as lists, and some as JSON encoded strings
    list_score_submission = submission_factory(
        approach__task=task,
        status=Submission.Status.SUCCEEDED,
        score=[{'dataset': 'Average', 'metrics': [{'name': 'dice', 'value': 0.9}]}],
    )
    string_score_submission = submission_factory(
        approach__task=task,
        status=Submission.Status.SUCCEEDED,
        score=json.dumps(visible_submission.score),
    )

    for submission in [visible_submission, list_score_submission]:
        resp = client.get(f'/submission/{submission.id}/score/')
        assert resp.status_code == 200
        assert resp.json() == submission.score

    resp = client.get(f'/submission/{string_score_submission.id}/score/')
    assert resp.status_code == 200
    assert resp.json() == json.loads(string_score_submission.score)

    for submission in [
        rejected_approach_submission,
        failed_submission,
        inactive_user_submission,
        unpublished_task_submission,
        hidden_task_submission,
    ]:
        assert client.get(f'/submission/{submission.id}/score/').status_code == 404

    # staff can see hidden tasks on the leaderboard, so they can see their scores too
    client.force_login(user_factory(is_staff=True))
    assert client.get(f'/submission/{hidden_task_submission.id}/score/').status_code == 200
    assert client.get(f'/submission/{unpublished_task_submission.id}/score/').status_code == 404
