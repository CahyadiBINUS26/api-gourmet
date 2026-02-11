from django.db import models


class Province(models.Model):
    province_id = models.CharField(max_length=10, primary_key=True)
    province_name = models.CharField(max_length=255)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'provinces'
        ordering = ['province_name']

    def __str__(self):
        return self.province_name


class City(models.Model):
    city_id = models.CharField(max_length=10, primary_key=True)
    province = models.ForeignKey(
        Province,
        on_delete=models.CASCADE,
        related_name='cities',
        db_column='province_id'
    )
    city_name = models.CharField(max_length=255)
    city_type = models.CharField(max_length=50, blank=True, null=True)  # e.g., "Kota", "Kabupaten"
    postal_code = models.CharField(max_length=10, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cities'
        ordering = ['city_name']
        verbose_name_plural = 'Cities'

    def __str__(self):
        return f"{self.city_type} {self.city_name}" if self.city_type else self.city_name


class District(models.Model):
    district_id = models.CharField(max_length=10, primary_key=True)
    city = models.ForeignKey(
        City,
        on_delete=models.CASCADE,
        related_name='districts',
        db_column='city_id'
    )
    district_name = models.CharField(max_length=255)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'districts'
        ordering = ['district_name']

    def __str__(self):
        return self.district_name


class SubDistrict(models.Model):
    subdistrict_id = models.CharField(max_length=10, primary_key=True)
    district = models.ForeignKey(
        District,
        on_delete=models.CASCADE,
        related_name='subdistricts',
        db_column='district_id'
    )
    subdistrict_name = models.CharField(max_length=255)
    postal_code = models.CharField(max_length=20, blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'subdistricts'
        ordering = ['subdistrict_name']

    def __str__(self):
        return self.subdistrict_name
