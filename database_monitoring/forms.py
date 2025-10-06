from django import forms
from django.contrib.auth import get_user_model
from .models import DatabaseServer, DatabaseType

User = get_user_model()

class DatabaseServerForm(forms.ModelForm):
    class Meta:
        model = DatabaseServer
        fields = [
            'name', 'database_type', 'hostname', 'port', 'username', 
            'password', 'environment', 'description'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., Production SQL Server',
                'required': True
            }),
            'database_type': forms.Select(attrs={
                'class': 'form-select',
                'required': True,
                'onchange': 'updatePortByDatabaseType(this)'
            }),
            'hostname': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., localhost or 192.168.1.100',
                'required': True
            }),
            'port': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': '1433',
                'min': 1,
                'max': 65535,
                'required': True
            }),
            'username': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g., sa',
                'required': True
            }),
            'password': forms.PasswordInput(attrs={
                'class': 'form-control',
                'placeholder': 'Database password',
                'required': True
            }),
            'environment': forms.Select(attrs={
                'class': 'form-select'
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Optional description for this database server'
            })
        }
        help_texts = {
            'name': 'A friendly name to identify this database server',
            'hostname': 'Server hostname or IP address',
            'port': 'Database port number (automatically set based on database type)',
            'username': 'Database username with monitoring privileges',
            'password': 'Password for the database user',
            'description': 'Optional description or notes about this server'
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        # Set default database type to SQL Server if available
        if not self.instance.pk:
            try:
                sqlserver_type = DatabaseType.objects.get(name='sqlserver')
                self.fields['database_type'].initial = sqlserver_type
            except DatabaseType.DoesNotExist:
                pass

    def clean_port(self):
        port = self.cleaned_data.get('port')
        if port and (port < 1 or port > 65535):
            raise forms.ValidationError('Port number must be between 1 and 65535.')
        return port

    def clean_hostname(self):
        hostname = self.cleaned_data.get('hostname')
        if hostname:
            hostname = hostname.strip().lower()
            # Basic hostname validation
            if not hostname:
                raise forms.ValidationError('Hostname cannot be empty.')
        return hostname

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            username = username.strip()
            if not username:
                raise forms.ValidationError('Username cannot be empty.')
        return username

    def clean(self):
        cleaned_data = super().clean()
        hostname = cleaned_data.get('hostname')
        port = cleaned_data.get('port')
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')
        
        # Ensure all required connection fields are provided
        if not all([hostname, port, username, password]):
            raise forms.ValidationError(
                'All connection fields (hostname, port, username, password) are required.'
            )
        
        return cleaned_data 