"""
Predefined pages available for parsing.
"""

from app.schemas.parse_entities import AvailableCities, ProviderPage

PROVIDER_PAGE_REGISTRY: dict[AvailableCities, ProviderPage] = {
    AvailableCities.ARCHANGELSK: ProviderPage(
        url="https://archangelsk.rt.ru/b2b/events",
        base_url="https://archangelsk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.ARCHANGELSK,
    ),
    AvailableCities.ASTRAKHAN: ProviderPage(
        url="https://www.telplus.ru/kvartira/novosti/",
        base_url="https://www.telplus.ru/kvartira/novosti/",
        provider="Телплюс",
        city=AvailableCities.ASTRAKHAN,
    ),
    AvailableCities.VORONEZH: ProviderPage(
        url="https://voronezh.rt.ru/b2b/events",
        base_url="https://voronezh.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.VORONEZH,
    ),
    AvailableCities.YOSHKAR_OLA: ProviderPage(
        url="https://maryel.rt.ru/b2b/events",
        base_url="https://maryel.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.YOSHKAR_OLA,
    ),
    AvailableCities.LIPETSK: ProviderPage(
        url="https://lipetsk.rt.ru/b2b/events",
        base_url="https://lipetsk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.LIPETSK,
    ),
    AvailableCities.CHEBOKSARY: ProviderPage(
        url="https://chuvashiya.rt.ru/b2b/events",
        base_url="https://chuvashiya.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.CHEBOKSARY,
    ),
    AvailableCities.CHELYABINSK: ProviderPage(
        url="https://chelyabinsk.rt.ru/b2b/events",
        base_url="https://chelyabinsk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.CHELYABINSK,
    ),
    AvailableCities.BRYANSK: ProviderPage(
        url="https://bryansk.rt.ru/b2b/events",
        base_url="https://bryansk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.BRYANSK,
    ),
    AvailableCities.EKATERINBURG: ProviderPage(
        url="https://profintel.ru/news/",
        base_url="https://profintel.ru",
        provider="Инсис",
        city=AvailableCities.EKATERINBURG,
    ),
    AvailableCities.IVANOVO: ProviderPage(
        url="https://ivanovo.rt.ru/b2b/events",
        base_url="https://ivanovo.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.IVANOVO,
    ),
    AvailableCities.IRKUTSK: ProviderPage(
        url="https://irkutsk.rt.ru/b2b/events",
        base_url="https://irkutsk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.IRKUTSK,
    ),
    AvailableCities.KEMEROVO: ProviderPage(
        url="https://kemerovo.rt.ru/b2b/events",
        base_url="https://kemerovo.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.KEMEROVO,
    ),
    AvailableCities.KRASNOYARSK: ProviderPage(
        url="https://krasnoyarsk.rt.ru/b2b/events",
        base_url="https://krasnoyarsk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.KRASNOYARSK,
    ),
    AvailableCities.KURGAN: ProviderPage(
        url="https://kurgan.rt.ru/b2b/events",
        base_url="https://kurgan.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.KURGAN,
    ),
    AvailableCities.RYAZAN: ProviderPage(
        url="https://ryazan.rt.ru/b2b/events",
        base_url="https://ryazan.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.RYAZAN,
    ),
    AvailableCities.SMOLENSK: ProviderPage(
        url="https://smolensk.rt.ru/b2b/events",
        base_url="https://smolensk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.SMOLENSK,
    ),
    AvailableCities.STARIY_OSKOL: ProviderPage(
        url="https://belgorod.rt.ru/-staryj-oskol-/b2b/events",
        base_url="https://belgorod.rt.ru/-staryj-oskol-/b2b",
        provider="Ростелеком",
        city=AvailableCities.STARIY_OSKOL,
    ),
    AvailableCities.SURGUT: ProviderPage(
        url="https://hanty.rt.ru/-surgut-/b2b/events",
        base_url="https://hanty.rt.ru/-surgut-/b2b",
        provider="Ростелеком",
        city=AvailableCities.SURGUT,
    ),
    AvailableCities.TAMBOV: ProviderPage(
        url="https://tambov.rt.ru/b2b/events",
        base_url="https://tambov.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.TAMBOV,
    ),
    AvailableCities.TOLYATTI: ProviderPage(
        url="https://samara.rt.ru/-toljatti-/b2b/events",
        base_url="https://samara.rt.ru/-toljatti-/b2b",
        provider="Ростелеком",
        city=AvailableCities.TOLYATTI,
    ),
    AvailableCities.ULYANOVSK: ProviderPage(
        url="https://ulyanovsk.rt.ru/b2b/events",
        base_url="https://ulyanovsk.rt.ru/b2b",
        provider="Ростелеком",
        city=AvailableCities.ULYANOVSK,
    ),
}


def get_page_url_by_city(city: AvailableCities):
    return PROVIDER_PAGE_REGISTRY.get(city).url


def get_provider_by_city(city: AvailableCities):
    return PROVIDER_PAGE_REGISTRY.get(city).provider
