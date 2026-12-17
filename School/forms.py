from html import escape
from html.parser import HTMLParser
from urllib.parse import urlsplit

from django import forms
from django.utils.html import strip_tags

from .models import Infrastructure


class _InfrastructureHTMLSanitizer(HTMLParser):
    allowed_tags = {
        "p", "br", "strong", "b", "em", "i", "u", "s",
        "h1", "h2", "h3", "blockquote", "a",
    }
    void_tags = {"br"}
    blocked_tags = {"script", "style"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.open_tags = []
        self.blocked_stack = []

    def handle_starttag(self, tag, attrs):
        if self.blocked_stack:
            if tag in self.blocked_tags:
                self.blocked_stack.append(tag)
            return
        if tag in self.blocked_tags:
            self.blocked_stack.append(tag)
            return
        if tag not in self.allowed_tags:
            return

        if tag == "a":
            href = dict(attrs).get("href")
            safe_href = self._safe_href(href) if href else None
            self.parts.append(
                f'<a href="{escape(safe_href, quote=True)}">' if safe_href else "<a>"
            )
        else:
            self.parts.append(f"<{tag}>")

        if tag not in self.void_tags:
            self.open_tags.append(tag)

    def handle_endtag(self, tag):
        if self.blocked_stack:
            if tag == self.blocked_stack[-1]:
                self.blocked_stack.pop()
            return
        if tag in self.void_tags or tag not in self.open_tags:
            return

        while self.open_tags:
            open_tag = self.open_tags.pop()
            self.parts.append(f"</{open_tag}>")
            if open_tag == tag:
                break

    def handle_data(self, data):
        if not self.blocked_stack:
            self.parts.append(escape(data))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.void_tags:
            self.handle_endtag(tag)

    @staticmethod
    def _safe_href(value):
        candidate = "".join(char for char in value.strip() if ord(char) > 32)
        if not candidate or candidate.startswith(("//", "\\\\")):
            return None
        scheme = urlsplit(candidate).scheme.lower()
        if scheme and scheme not in {"http", "https", "mailto"}:
            return None
        return candidate

    def get_html(self):
        while self.open_tags:
            self.parts.append(f"</{self.open_tags.pop()}>")
        return "".join(self.parts)


class InfrastructureForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields["image"].required = False

    class Meta:
        model = Infrastructure
        fields = ("image", "category", "description", "details")
        widgets = {
            "image": forms.ClearableFileInput(attrs={
                "class": "form-control",
                "accept": "image/*",
            }),
            "category": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter category",
                "maxlength": 100,
            }),
            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 3,
                "maxlength": 300,
                "placeholder": "Enter short description",
            }),
            "details": forms.Textarea(attrs={
                "class": "form-control d-none",
                "rows": 8,
                "id": "infrastructureDetails",
                "aria-describedby": "infrastructureDetailsError",
            }),
        }

    def clean_details(self):
        sanitizer = _InfrastructureHTMLSanitizer()
        sanitizer.feed(self.cleaned_data["details"])
        sanitizer.close()
        details = sanitizer.get_html()
        if not strip_tags(details).replace("&nbsp;", "").strip():
            raise forms.ValidationError("Please enter infrastructure details.")
        return details
