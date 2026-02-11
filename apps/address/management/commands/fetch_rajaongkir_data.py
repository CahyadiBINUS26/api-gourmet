from django.core.management.base import BaseCommand
from django.db import transaction
from apps.address.models import Province, City, District, SubDistrict
from utils.rajaongkir.rajaongkir_client import RajaOngkirClient


class Command(BaseCommand):
    help = 'Fetch and populate address data from RajaOngkir API'

    def add_arguments(self, parser):
        parser.add_argument(
            '--provinces-only',
            action='store_true',
            help='Only fetch provinces',
        )
        parser.add_argument(
            '--cities-only',
            action='store_true',
            help='Only fetch cities',
        )
        parser.add_argument(
            '--districts-only',
            action='store_true',
            help='Only fetch districts',
        )
        parser.add_argument(
            '--subdistricts-only',
            action='store_true',
            help='Only fetch subdistricts',
        )

    def handle(self, *args, **options):
        client = RajaOngkirClient()

        provinces_only = options['provinces_only']
        cities_only = options['cities_only']
        districts_only = options['districts_only']
        subdistricts_only = options['subdistricts_only']

        # If no specific flag, fetch all
        fetch_all = not any([provinces_only, cities_only, districts_only, subdistricts_only])

        try:
            if fetch_all or provinces_only:
                self.fetch_provinces(client)

            if fetch_all or cities_only:
                self.fetch_cities(client)

            if fetch_all or districts_only:
                self.fetch_districts(client)

            if fetch_all or subdistricts_only:
                self.fetch_subdistricts(client)

            self.stdout.write(self.style.SUCCESS('Successfully populated address data!'))

        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error: {str(e)}'))
            raise

    def fetch_provinces(self, client):
        self.stdout.write('Fetching provinces...')
        provinces_data = client.get_province_list()
        
        if not provinces_data:
            self.stdout.write(self.style.WARNING('No provinces data returned'))
            return
            
        # Print first item to see structure
        self.stdout.write(f'Sample data: {provinces_data[0]}')
        
        with transaction.atomic():
            for prov in provinces_data:
                # Handle different possible field names
                province_id = str(prov.get('province_id') or prov.get('id'))
                province_name = prov.get('province_name') or prov.get('name') or prov.get('province')
                
                Province.objects.update_or_create(
                    province_id=province_id,
                    defaults={
                        'province_name': province_name
                    }
                )
        
        self.stdout.write(self.style.SUCCESS(f'✓ Saved {len(provinces_data)} provinces'))

    def fetch_cities(self, client):
        self.stdout.write('Fetching cities...')
        provinces = Province.objects.all()
        total_cities = 0

        for province in provinces:
            try:
                cities_data = client.get_kota_list(province.province_id)
                if not cities_data:
                    self.stdout.write(f'  - Province {province.province_name}: no cities returned')
                    continue

                # normalize and save
                with transaction.atomic():
                    saved = 0
                    for city in cities_data:
                        city_id = str(city.get('city_id') or city.get('id') or city.get('cityId') or city.get('id_city') or '')
                        if not city_id:
                            self.stdout.write(self.style.WARNING(f'    Skipping city with missing id: {city}'))
                            continue

                        city_name = city.get('city_name') or city.get('name') or city.get('city') or ''
                        city_type = city.get('type') or city.get('city_type') or ''
                        postal_code = city.get('postal_code') or city.get('postalCode') or ''

                        City.objects.update_or_create(
                            city_id=city_id,
                            defaults={
                                'province_id': province.province_id,
                                'city_name': city_name,
                                'city_type': city_type,
                                'postal_code': postal_code,
                            }
                        )
                        saved += 1

                total_cities += saved
                self.stdout.write(f'  ✓ Province {province.province_name}: {saved} cities')
            
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'  ✗ Province {province.province_name}: {str(e)}'))
        
        self.stdout.write(self.style.SUCCESS(f'✓ Saved {total_cities} cities total'))

    def fetch_districts(self, client):
        self.stdout.write('Fetching districts...')
        cities = City.objects.all()
        total_districts = 0

        for city in cities:
            try:
                districts_data = client.get_kecamatan_list(city.city_id)

                if not districts_data:
                    self.stdout.write(f'  - City {city.city_name}: no districts returned')
                    continue

                with transaction.atomic():
                    saved = 0
                    for district in districts_data:
                        district_id = str(district.get('district_id') or district.get('id') or district.get('districtId') or '')
                        if not district_id:
                            self.stdout.write(self.style.WARNING(f'    Skipping district with missing id: {district}'))
                            continue

                        district_name = district.get('district_name') or district.get('name') or ''

                        District.objects.update_or_create(
                            district_id=district_id,
                            defaults={
                                'city_id': city.city_id,
                                'district_name': district_name,
                            }
                        )
                        saved += 1

                total_districts += saved
                self.stdout.write(f'  ✓ City {city.city_name}: {saved} districts')
            
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'  ✗ City {city.city_name}: {str(e)}'))
        
        self.stdout.write(self.style.SUCCESS(f'✓ Saved {total_districts} districts total'))

    def fetch_subdistricts(self, client):
        self.stdout.write('Fetching subdistricts...')
        districts = District.objects.all()
        total_subdistricts = 0

        for district in districts:
            try:
                subdistricts_data = client.get_desa_list(district.district_id)

                if not subdistricts_data:
                    continue

                with transaction.atomic():
                    saved = 0
                    for subdist in subdistricts_data:
                        sub_id = str(subdist.get('subdistrict_id') or subdist.get('id') or subdist.get('subdistrictId') or subdist.get('sub_district_id') or '')
                        if not sub_id:
                            self.stdout.write(self.style.WARNING(f'    Skipping subdistrict with missing id: {subdist}'))
                            continue

                        sub_name = subdist.get('subdistrict_name') or subdist.get('name') or subdist.get('sub_district') or ''
                        # Try common postal code field names
                        postal_code = (
                            subdist.get('postal_code')
                            or subdist.get('postalCode')
                            or subdist.get('zip_code')
                            or subdist.get('zip')
                            or subdist.get('postal')
                            or ''
                        )

                        SubDistrict.objects.update_or_create(
                            subdistrict_id=sub_id,
                            defaults={
                                'district_id': district.district_id,
                                'subdistrict_name': sub_name,
                                'postal_code': postal_code,
                            }
                        )
                        saved += 1

                total_subdistricts += saved

                # Only show progress every 100 districts to avoid spam
                if total_subdistricts % 100 == 0:
                    self.stdout.write(f'  Progress: {total_subdistricts} subdistricts...')
            
            except Exception as e:
                self.stdout.write(self.style.WARNING(f'  ✗ District {district.district_name}: {str(e)}'))
        
        self.stdout.write(self.style.SUCCESS(f'✓ Saved {total_subdistricts} subdistricts total'))
