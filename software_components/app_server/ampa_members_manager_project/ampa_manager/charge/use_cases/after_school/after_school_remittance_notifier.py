from django.conf import settings
from django.utils.formats import date_format
from django.utils.translation import gettext

from ampa_manager.academic_course.models.academic_course import AcademicCourse
from ampa_manager.academic_course.models.active_course import ActiveCourse
from ampa_manager.charge.models.after_school_charge.after_school_remittance import AfterSchoolRemittance
from ampa_manager.charge.use_cases.membership.mail_notifier_result import MailNotifierResult
from ampa_manager.utils.mailer import Mailer


class AfterSchoolRemittanceNotifier:
    MAIL_SUBJECT = 'Cuota de extraescolares | Eskolaz kanpoko kuota'
    MAIL_TEMPLATE = 'emails/after_school_remittance_email.html'
    ERROR_NO_PAYMENT_DATE = 'La remesa no tiene fecha de pago'
    TYPE_ENROLLMENT = 'ENROLLMENT'
    TYPE_FIRST_FEE = 'FIRST_FEE'
    TYPE_LAST_FEE = 'LAST_FEE'

    def __init__(self, remittance: AfterSchoolRemittance, notify_type: str):
        self.notify_type: str = notify_type
        self.remittance: AfterSchoolRemittance = remittance
        self.course: AcademicCourse = ActiveCourse.load()
        self.pay_date: str = self.__get_formatted_pay_date()

    def test_notify(self) -> MailNotifierResult:
        return self.__notify([settings.TEST_EMAIL_RECIPIENT])

    def notify(self) -> MailNotifierResult:
        return self.__notify(self.__get_remittance_emails())

    def __notify(self, emails: list[str]) -> MailNotifierResult:
        if not self.pay_date:
            return MailNotifierResult(error=self.ERROR_NO_PAYMENT_DATE)
        return Mailer.send_template_mail(
            bcc_recipients=emails,
            subject=self.MAIL_SUBJECT,
            body_html_template=self.MAIL_TEMPLATE,
            body_html_context=self.__get_template_context(),
            body_text_content=self.__get_text_content()
        )

    def __get_template_context(self):
        return {
            'course': str(self.course),
            'pay_date': self.pay_date,
            'notify_type': self.notify_type,
        }

    def __get_text_content(self) -> str:
        if self.notify_type == self.TYPE_ENROLLMENT:
            return (
                f'En los próximos días te cobraremos la matrícula de las extraescolares del curso {self.course}. \n'
                f'- Fecha de cobro: {self.pay_date}. \n'
                f'\n\n'
                f'Datozen egunetan {self.course} ikasturteko eskolaz kanpoko matrikulak kobratuko dizkizugu. \n'
                f'- Kobrantza-data: {self.pay_date}. \n'
            )
        elif self.notify_type == self.TYPE_FIRST_FEE:
            return (
                f'En los próximos días te cobraremos la primera cuota de las extraescolares del curso {self.course}. \n'
                f'- Fecha de cobro: {self.pay_date}. \n'
                f'\n\n'
                f'Datozen egunetan {self.course} ikasturteko eskolaz kanpoko lehen kuota kobratuko dizugu. \n'
                f'- Kobrantza-data: {self.pay_date}. \n'
            )
        elif self.notify_type == self.TYPE_LAST_FEE:
            return (
                f'En los próximos días te cobraremos la última cuota de las extraescolares del curso {self.course}. \n'
                f'- Fecha de cobro: {self.pay_date}. \n'
                f'\n\n'
                f'Datozen egunetan {self.course} ikasturteko eskolaz kanpoko azken kuota kobratuko dizugu. \n'
                f'- Kobrantza-data: {self.pay_date}. \n'
            )
        else:
            return gettext('Unknown renew status')

    def __get_formatted_pay_date(self) -> str:
        if not self.remittance.payment_date:
            return ''
        return date_format(self.remittance.payment_date, "l, j \\d\\e F")

    def __get_remittance_emails(self):
        emails = []
        for receipt in self.remittance.receipts.all():
            family = receipt.after_school_registration.child.family
            if family.email and family.email not in emails:
                emails.append(family.email)
            if family.secondary_email and family.secondary_email not in emails:
                emails.append(family.secondary_email)
        return emails
