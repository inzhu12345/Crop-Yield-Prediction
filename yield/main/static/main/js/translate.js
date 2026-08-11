const translations = {
    kk: {
        home: "Басты бет",
        climate: "Құрғақшылық картасы",
        yield: "Өнім болжамы",
        farmer: "Фермер есебі",
        analytics: "Графиктер",

        selectYear: "Жыл таңдау",
        selectedStation: "Таңдалған метеонүкте",
        selectedDistrict: "Таңдалған аудан",
        clickStation: "Картадағы нүктені басыңыз",

        temperature: "Температура",
        precipitation: "Жауын-шашын",
        droughtIndex: "Құрғақшылық индексі",
        ndvi: "Өсімдіктің жасылдық деңгейі",

        yieldTitle: "🌾 Өнім болжамы",
        yieldSubtitle: "Аудан бойынша бидай өнімін алдын ала бағалау",

        climatePageTitle: "🌦️ Құрғақшылық картасы",
        climatePageSubtitle: "Сәуір–тамыз аралығындағы климат, SPI және NDVI көрсеткіштері",

        yieldLevel: "Өнім деңгейі",
        spiLevel: "SPI деңгейі"
    },

    ru: {
        home: "Главная",
        climate: "Карта засухи",
        yield: "Прогноз урожайности",
        farmer: "Расчет фермера",
        analytics: "Графики",

        selectYear: "Выбор года",
        selectedStation: "Выбранная метеостанция",
        selectedDistrict: "Выбранный район",
        clickStation: "Нажмите точку на карте",

        temperature: "Температура",
        precipitation: "Осадки",
        droughtIndex: "Индекс засухи",
        ndvi: "Уровень растительности",

        yieldTitle: "🌾 Прогноз урожайности",
        yieldSubtitle: "Предварительная оценка урожайности пшеницы по районам",

        climatePageTitle: "🌦️ Карта засухи",
        climatePageSubtitle: "Климат, SPI и NDVI за период апрель–август",

        yieldLevel: "Уровень урожайности",
        spiLevel: "Уровень SPI"
    },

    en: {
        home: "Home",
        climate: "Drought Map",
        yield: "Yield Forecast",
        farmer: "Farmer Calculator",
        analytics: "Charts",

        selectYear: "Select year",
        selectedStation: "Selected weather station",
        selectedDistrict: "Selected district",
        clickStation: "Click a point on the map",

        temperature: "Temperature",
        precipitation: "Precipitation",
        droughtIndex: "Drought index",
        ndvi: "Vegetation index",

        yieldTitle: "🌾 Yield Forecast",
        yieldSubtitle: "Preliminary wheat yield assessment by district",

        climatePageTitle: "🌦️ Drought Map",
        climatePageSubtitle: "Climate, SPI and NDVI indicators for April–August",

        yieldLevel: "Yield level",
        spiLevel: "SPI level"
    }
};

let nameTranslations = {};

function getCurrentLang() {
    return (
        localStorage.getItem("language") ||
        localStorage.getItem("lang") ||
        localStorage.getItem("siteLanguage") ||
        "kk"
    );
}

function saveLanguage(lang) {
    localStorage.setItem("language", lang);
    localStorage.setItem("lang", lang);
    localStorage.setItem("siteLanguage", lang);
}

async function loadNameTranslations() {
    try {
        const response = await fetch("/static/main/js/name_translations.json");

        if (!response.ok) {
            throw new Error("name_translations.json not found");
        }

        nameTranslations = await response.json();
    } catch (e) {
        console.warn("Name translations not loaded:", e);
        nameTranslations = {};
    }
}

function translateName(type, name, lang = null) {
    const currentLang = lang || getCurrentLang();

    if (
        nameTranslations[type] &&
        nameTranslations[type][name] &&
        nameTranslations[type][name][currentLang]
    ) {
        return nameTranslations[type][name][currentLang];
    }

    return name;
}

function setLanguage(lang) {
    saveLanguage(lang);

    document.documentElement.lang = lang;

    document.querySelectorAll("[data-i18n]").forEach(el => {
        const key = el.getAttribute("data-i18n");

        if (translations[lang] && translations[lang][key]) {
            el.innerHTML = translations[lang][key];
        }
    });
}

document.addEventListener("DOMContentLoaded", async function () {
    await loadNameTranslations();

    const savedLang = getCurrentLang();

    const langSelect = document.getElementById("language-select");

    if (langSelect) {
        langSelect.value = savedLang;

        langSelect.addEventListener("change", function () {
            setLanguage(this.value);

            if (
                window.location.pathname.includes("yield-map") ||
                window.location.pathname.includes("climate") ||
                window.location.pathname.includes("farmer") ||
                window.location.pathname.includes("analytics")
            ) {
                location.reload();
            }
        });
    }

    setLanguage(savedLang);
});