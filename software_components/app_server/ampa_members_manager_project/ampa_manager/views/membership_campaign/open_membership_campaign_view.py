from django.shortcuts import render

from ampa_manager.views.membership_campaign.base_membership_campaign_view import BaseMembershipCampaignView


class OpenMembershipCampaignView(BaseMembershipCampaignView):
    HTML_TEMPLATE = 'membership_campaign/open_membership_campaign.html'
    VIEW_NAME = 'open_members_campaign'

    @classmethod
    def get_context(cls) -> dict:
        context = super().get_context()
        context.update({})
        return context

    @classmethod
    def get(cls, request):
        return render(request, cls.HTML_TEMPLATE, cls.get_context())
