from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


class CustomUserAdmin(UserAdmin):
    model = CustomUser
    list_display = ['email', 'username', 'level', 'target_band', 'is_staff']
    fieldsets = UserAdmin.fieldsets + (
        ('Qo\'shimcha', {'fields': ('level', 'target_band', 'avatar', 'bio', 'daily_reminder')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Qo\'shimcha', {'fields': ('email', 'level')}),
    )
    search_fields = ('email', 'username')
    ordering = ('email',)


admin.site.register(CustomUser, CustomUserAdmin)
