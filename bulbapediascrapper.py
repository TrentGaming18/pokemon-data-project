
import requests
import bs4
import csv
import os
import pandas as pd
from tqdm import tqdm
from multiprocessing import Pool
from collections import OrderedDict

# Information that will be extracted for each Pokemon 
# - DexNum: National dex number for the Pokemon
# - Name: Name of the Pokemon
# - Type: Pokemon's type as a list
# - Abilities: Pokemon's abilities as a list
# - Hidden Ability: Pokemon's hidden abilities as a list
# - Generation: generation where it was introduced
# - Hp: Hp base stat
# - Attack: Attack base stat
# - Defense: Defense base stat
# - SpecialAttack: Special attack base stat
# - SpecialDefense: Special defense base stat
# - Speed: Speed base stat
# - TotalStats: Total stats (sum of the previous six stats)
# - GenderProbM: Probability of a Pokémon of that species being male (if it has unknown gender, it will be None)
# - Weight (kg): Weight in kg
# - Height (m): Height in m
# - CatchRate: Capture rate of that Pokémon
# - EggCycles: Number of cycles (steps, the number of steps in each cycle varies among games) to hatch an egg of that Pokémon
# - EggGroup: Egg Group(s) of that Pokémon
# - LevelingRate: Class of the XP growth of that Pokémon
# - BaseFriendship: Base friendship of that Pokémon
# - IsLegendary: Denotes if it is a legendary pokemon
# - IsLegendary: Denotes if it is a legendary pokemon
# - IsMythical: Denotes if it is a mythical pokemon
# - IsUltraBeast: Denotes if it is an ultra beast
# - HasMega: Has a Mega evolution
# - EvoStage: Evolution Stage of that Pokémon
# - TotalEvoStages: Total evolution stages for that Pokémon
# - PreevoName: Name of that Pokémon's preevolution

INFO = [
    'DexNum', 'Name', 'Type', 'Abilities', 'HiddenAbility', 'Generation', 
    'Hp', 'Attack', 'Defense', 'SpecialAttack', 'SpecialDefense', 'Speed', 'TotalStats', 
    'GenderProbM', 'Weight', 'Height',
    'CatchRate', 'EggCycles', 'EggGroup', 'LevelingRate', 'BaseFriendship', 
    'IsLegendary', 'IsMythical', 'IsUltraBeast', 'HasMega', 
    'EvoStage', 'TotalEvoStages', 'PreevoName'
]

MAIN_PAGE_URL = 'http://bulbapedia.bulbagarden.net'                                             # Main page URL for Bulbapedia
NATIONAL_DEX_URL = MAIN_PAGE_URL + '/wiki/List_of_Pokémon_by_National_Pokédex_number'           # URL of the National Dex
CURRENT_FILE_PATH = os.path.dirname(os.path.abspath(__file__))                                  # CSV path
REGIONAL_VARIATIONS = ['Alolan', 'Galarian', 'Hisuian', 'Paldean']

for elem in INFO:
    assert elem in [
    'DexNum', 'Name', 'Type', 'Abilities', 'HiddenAbility', 'Generation', 
    'Hp', 'Attack', 'Defense', 'SpecialAttack', 'SpecialDefense', 'Speed', 'TotalStats', 
    'GenderProbM', 'Weight', 'Height',
    'CatchRate', 'EggCycles', 'EggGroup', 'LevelingRate', 'BaseFriendship', 
    'IsLegendary', 'IsMythical', 'IsUltraBeast', 'HasMega', 
    'EvoStage', 'TotalEvoStages', 'PreevoName'
]
    
all_pkmn_data = []                                                                              # This array will contain all the scraped Pokemon data
scrapped = []

def extractName(link):
    """Extracts a Pokemon's name from an HTML link element, considers regional variants and form descriptors"""
    name = ''                                                                                   # Initialize an empty string
    small_tag = link.find_next_sibling('small')

    if small_tag is None: 
        # No <small> tag means there's no other form
        name = link.text.strip()
    else:
        # Extract and clean the text from the <small> tag
        small_text = small_tag.text.strip()

        # Check if the first word in the <small> tag is a recognized regional form
        first = small_text.split(" ")[0]
        if first in REGIONAL_VARIATIONS:
            # Format regional forms as "RegionalName PokemonName"
            name = f"{first} {link.text.strip()}"
        else:
            # Format non-regional forms as "PokemonName Form"
            name = f"{link.text.strip()} {small_text}"

    return name.strip()

def extractURLs():
    """Retrieves the URLs of all Pokémon in the National Pokédex, returning a dictionary of Pokémon names as keys and their URLs as values"""
    req = requests.get(NATIONAL_DEX_URL)                                                        # Send the GET request to the National Dex Page

    soup = bs4.BeautifulSoup(req.text, "html.parser")                                           # Parse the HTML using BeautifulSoup

    file_path = os.path.abspath(os.path.join(CURRENT_FILE_PATH, os.pardir)) + "/data/demofile3.txt"
    with open(file_path, "w+") as f:
        f.write(soup.prettify())                                                                # Write the prettified HTML to the file

    # Find all <a> tags with a title containing "(Pokémon)" (Pokémon links)
    links = soup.find_all('a', title=lambda t: t and "(Pokémon)" in t)

    # Build and return a dictionary with Pokémon names as keys and their URLs as values
    pokemon_urls = {}
    for link in links:
        pokemon_name = extractName(link)                                                        # Get the Pokémon name
        pokemon_url = link.get('href')                                                          # Get the URL from the href attribute
        pokemon_urls[pokemon_name] = pokemon_url                                                # Add name and URL to the dictionary

    return pokemon_urls                                                                         # Return the dictionary with Pokémon names and their URLs


def selectCorrectStats(name, form, stat_list):
    """
    Auxiliary function for selecting the stats from the corrent table in the URL
        Parameters:
            - form: Form of the Pokémon
            - stat_list: List containing all the a sections of those statistics
        Returns:
            - selected_index: Index containing the correct statistics location
    """
    # We need to calculate first the list of different possible forms that Pokémon has

    listforms = []
    for a in stat_list:
        if not a.parent.find_previous('h5') is None:
            listforms.append(a.parent.find_previous('h5').text)
        else:
            listforms.append('')

    if name == 'Galarian Darmanitan':                                                           # Exception
        form = 'Standard Mode'
    
    #print(f"{name}, {form}, {listforms}")
    """
    newform = form
    
    if not newform in listforms:
        newform = f"{name.split()[0]} {form}"
        if not newform in listforms:
            newform = f"{form} {name.split()[0]}"
            if not newform in listforms:
                if newform.split()[0] in REGIONAL_VARIATIONS:
                    newform = listforms[0]

    form = newform
    """

    #print(listforms)
    
    # After that, we will select the correct stats, according to its form, comparing the titles of the tables
    selected = False
    selected_index = len(listforms)-1
    while not selected and selected_index > -1:
        if listforms[selected_index] in [form, name]:
            if not(stat_list[selected_index].parent.find_next_sibling('div') is None) and not(len(stat_list[selected_index].parent.find_next_sibling('div').text) < 1) and not(len(stat_list[selected_index].parent.find_next_sibling('div').text) > 3):
                selected = True
        if not selected:
            selected_index -= 1

    # If the tables of the tables do not correspond to the form, we will select the last ones (most updated ones) containing valid values
    if not selected:
        selected_index = len(listforms)-1
        while not selected and selected_index > -1:
            if not(stat_list[selected_index].parent.find_next_sibling('div') is None) and not(len(stat_list[selected_index].parent.find_next_sibling('div').text) < 1) and not(len(stat_list[selected_index].parent.find_next_sibling('div').text) > 3):
                selected = True
            if not selected:
                selected_index -= 1

    print(stat_list[selected_index].parent.find_next_sibling('div').text)
    return selected_index


def getPokemonTypes(s, name, basename, form):
    """
    Auxiliary function to return the Pokemon's types as a list (it wil lbe useful regarding type effectiveness)
        Parameters:
            - s: Beautiful soup object containing the webpage's code
            - name: Name of the Pokémon
            - form: Form of that Pokémon
        Returns:
            - types: List containing the types of the Pokémon 
    """
    newform = ''
    if name == 'Galarian Darmanitan':
        newform = 'Galarian Standard Mode'
    elif name == 'Galarian Darmanitan Zen Mode':
        newform = 'Galarian Zen Mode'
    elif name == 'Floette Red Flower':
        newform = 'Floette'
    elif name == 'Floette Blue Flower':
        newform = 'Floette'
    elif name == 'Floette Yellow Flower':
        newform = 'Floette'
    elif name == 'Floette Orange Flower':
        newform = 'Floette'  
    elif name == 'Floette White Flower':
        newform = 'Floette'  
    else:
        newform = form
    types_occurrencies = s.find_all('a', href=lambda t: t and "(type)" in t)
    types = []
    j = 0
    
    while not types_occurrencies[j].find_next('small').get_text().replace(u'\xa0', u' ') in [None, '', name, newform, f"{basename} {newform}", f"{newform} {basename}"]:
        
        j = j+1
    types.append(types_occurrencies[j].get_text().replace(u'\xa0', u' '))
    if types_occurrencies[j+1].get_text() != 'Unknown':
        types.append(types_occurrencies[j+1].get_text().replace(u'\xa0', u' '))
    if types == ['Unknown']:
        types = [types_occurrencies[0].get_text().replace(u'\xa0', u' ')]
        if types_occurrencies[1].get_text() != 'Unknown':
            types.append(types_occurrencies[1].get_text().replace(u'\xa0', u' '))
    return types


def getPokemonData(name, inputUrl):   
    """
    Gets the data of a Pokémon given its URL, and appends to the array containing all information
        Parameters:
            - inputUrl: The Pokémon's URL
        Returns:
            - pokemonData: List containing the data for the given Pokémon, in the same order as in INFO
    """
    #print(f"{name}, {inputUrl}")
    pokemonData = []                                                                    # Initialization
    htmlData = requests.get(MAIN_PAGE_URL + inputUrl)                                   # Request to that Pokémon's page, returning the result
    soup = bs4.BeautifulSoup(htmlData.text, "html.parser")                              # Returns the document as a nested data structure

    readenabilities = None
    readenhidden = None

    newname = ' '.join((''.join(name.title().split('(')[::-1])).split(')'))              # Remove parenthesis and give better ordering (Genesect, Darmanitan)
    newname = ' '.join(list(OrderedDict.fromkeys(newname.split()[::-1]))[::-1])          # Adress inconsistencies in some Pokémon Names (Groudon, Kyogre, Rotom, Kyurem...)
    newname = newname[:-1] + newname[-1].lower()                                         # F.I. Farfetch'D => Farfetch'd

    # Individual Fixes
    if newname == 'Darmanitan Galarian Form':
        newname = 'Galarian Darmanitan'
    if newname == 'Galarian Form Darmanitan Zen Mode':
        newname = 'Galarian Darmanitan Zen Mode'
    if newname == 'Porygon-z':
        newname = 'Porygon-Z'
    if newname == 'Oricorio Pa\'U Style':
        newname = 'Oricorio Pa\'u Style'

    form = None                                                                         # Form if the Pokémon has a form
    basename = None                                                                     # Base name of the Pokémon extracted from the URL
    if inputUrl[-10:] == '_(Pokémon)':                                                  # As URLs can end in '_(Pokémon)'
        basename = '\''.join(' '.join(inputUrl[6:-10].split('_')).split('%27'))         # For some names as Mr._Mime and Farfecht'd
    else:                                                                               # or (more usually) in '_(Pok%C3%A9mon)'
        basename = '\''.join(' '.join(inputUrl[6:-15].split('_')).split('%27'))         # For some names as Mr._Mime

    #print(basename)
    if basename + ' ' in name:
        form = name.replace(basename + ' ', "")
    elif ' ' + basename in name:
        form = name.replace(' ' + basename, "")
    else:
        form = newname
    
    
    print(f"{name}, {newname}, {form}")

    

    # Write the result from soup for testing
    f = open(os.path.abspath(os.path.join(CURRENT_FILE_PATH, os.pardir)) + "/data/demofile3.txt", "w+")
    f.write(soup.prettify())
    f.close()

    for elem in INFO:
        if elem == 'DexNum':                                                            # Get the National Pokedex ID of the Pokémon
            pokemonData.append((int) (soup.find_all('a', title=lambda t: t and "List of Pokémon by National Pokédex number" in t)[1].findChild().get_text()[1:]))
        
        elif elem == 'Name':                                                            # Get the name of the Pokémon
            pokemonData.append(newname)

        elif elem == 'Type':                                                            # Get the types of the Pokémon as a list (if it has only 1, the list will only contain 1 element)
            types = getPokemonTypes(soup, newname, basename, form)
            pokemontypes = types
            pokemonData.append(pokemontypes)
        
        elif elem == 'Abilities' or elem == 'HiddenAbility':                            # Get the possible abilities of that Pokémon (including hidden abilities)
            if readenabilities is None and readenhidden is None:
                    
                readenabilities = []
                readenhidden = []
                exceptborder = False

                newform = ''
                if newname == 'Galarian Darmanitan':                                    # Exceptions
                    newform = 'Galarian Standard Mode'
                elif newname == 'Galarian Darmanitan Zen Mode':
                    newform = 'Galarian Zen Mode'
                elif newname == 'Giratina Altered Forme':
                    newform = ''
                else:
                    newform = form

                if form == 'Incarnate Forme':                                           # Tornadus, Landorus, Thundurus and Enamorus
                    exceptborder = True
                if form == 'Altered Forme':
                    exceptborder = True
                if basename in ['Lycanroc', 'Necrozma', 'Slowbro', 'Zapdos', 'Ogerpon']:
                    exceptborder = True
                
                if newname in ['Zygarde 50% Forme', 'Zygarde 10% Forme']:
                    readenabilities = ['Aura Break', 'Power Construct']
                    readenhidden = []
                elif newname in ['Zygarde Complete Forme']:
                    readenabilities = ['Power Construct']
                    readenhidden = []
                else:

                    abilities = ''
                    existborder = False
                    passread = False


                    for row in soup.find('a', href=lambda t: t and "/wiki/Ability" in t).find_parent('tr').find_all('tr'):
                        if not row.find('td', style=lambda t: t and "border-top" in t) is None:
                            existborder = True

                    if existborder and not exceptborder:                                # Ursaluna, Calyrex...
                        if newname == newform:
                            abilities = soup.find('a', href=lambda t: t and "/wiki/Ability" in t).find_parent('tr').find_all('td', style=lambda t: t and not "border-top" in t)
                        else:
                            passread = True
                            abilities = soup.find('a', href=lambda t: t and "/wiki/Ability" in t).find_parent('tr').find_all('td', style=lambda t: t and "border-top" in t)
                    else:
                        abilities = soup.find('a', href=lambda t: t and "/wiki/Ability" in t).find_parent('tr').find_all("td")

                    for ab in abilities:
                        if passread:
                            newab = [ab]
                        else:
                            newab = ab.find_all("td")
                        for elem2 in newab:                                                                             # For each cell
                            #print(elem2)
                            if not elem2.find('a', title=lambda t: t and "(Ability)" in t) is None:                     # If it contains at least one ability
                                abnames = elem2.find_all('a', title=lambda t: t and "(Ability)" in t)                   # Obtains ability names
                                #print(abforms, '\n', abnames,'\n --- \n')
                                for elem3 in abnames:
                                    abforms = None                                                                      # Obtains the Pokémon's form having that ability
                                    next_small = elem3.find_next('small')
                                    if next_small and next_small in elem2:
                                        abforms = elem3.find_next('small').get_text().strip().replace(u'\xa0', u' ').split('/')
                                    else:
                                        abforms = ['']
                                    abname = elem3.get_text().replace('\\', '').replace(u'\xa0', u' ')
                                    for abform in abforms:
                                        if ' and ' in abform:
                                            if ' Hidden Ability' in abform:
                                                abforms2 = [fr + ' Hidden Ability' for fr in abform[:-15].split(' and ')]
                                            else:
                                                abforms2 = abform.split(' and ')
                                        else:
                                            abforms2 = [abform]
                                        for abform2 in abforms2:
                                            #print('||', abform2, abname, '||')
                                            if abform2 in ['', newname, newform, f"({newname})", f"({newform})", f"( {newname} )", f"( {newform} )", f"{newform} {basename}"]:                           # (...) Meowth's case, newform + basename Indeedee's case
                                                readenabilities.append(abname)
                                            if abform2 in [f"{newname} Hidden Ability", f"{newform} Hidden Ability", 'Hidden Ability', 'Gen IV+ Hidden Ability', 'Gen V+ Hidden Ability', 'Gen VI+ Hidden Ability', 'Gen VII+ Hidden Ability', 'Gen VIII+ Hidden Ability', 'Gen IX+ Hidden Ability', f"{newname} Gen IV+ Hidden Ability", f"{newname} Gen V+ Hidden Ability", f"{newname} Gen VI+ Hidden Ability", f"{newname} Gen VII+ Hidden Ability", f"{newname} Gen VIII+ Hidden Ability", f"{newname} Gen IX+ Hidden Ability", f"{newform} Gen IV+ Hidden Ability", f"{newform} Gen V+ Hidden Ability", f"{newform} Gen VI+ Hidden Ability", f"{newform} Gen VII+ Hidden Ability", f"{newform} Gen VIII+ Hidden Ability", f"{newform} Gen IX+ Hidden Ability",  f"Gen IV+ {newname} Hidden Ability", f"Gen V+ {newname} Hidden Ability", f"Gen VI+ {newname} Hidden Ability", f"Gen VII+ {newname} Hidden Ability", f"Gen VIII+ {newname} Hidden Ability", f"Gen IX+ {newname} Hidden Ability", f"Gen IV+ {newform} Hidden Ability", f"Gen V+ {newform} Hidden Ability", f"Gen VI+ {newform} Hidden Ability", f"Gen VII+ {newform} Hidden Ability", f"Gen VIII+ {newform} Hidden Ability", f"Gen IX+ {newform} Hidden Ability"]:
                                                readenhidden.append(abname)

                    readenabilities = list(filter(('Cacophony').__ne__, readenabilities))                               # Remove noisy Cacophony abilities
                    readenabilities = list(filter(('').__ne__, readenabilities))
                    
                    readenhidden = list(filter(('Cacophony').__ne__, readenhidden))                                     # Remove noisy Cacophony abilities
                    readenhidden = list(filter(('').__ne__, readenhidden))

            if elem == 'Abilities':
                pokemonData.append(readenabilities)
            else:
                pokemonData.append(readenhidden)


        elif elem == 'Generation':
            generation = None
            regional = form.split()[0]
            if name == 'Basculin White-Striped Form':                                                                   # only exception as in https://bulbapedia.bulbagarden.net/wiki/Regional_form
                generation = 'VIII'
            else:
                if regional in REGIONAL_VARIATIONS:
                    if regional == 'Alolan':
                        generation = 'VII'
                    elif regional in ['Galarian', 'Hisuian']:
                        generation = 'VIII'
                    elif regional == 'Paldean':
                        generation = 'IX'
                else:
                    generation = soup.find('a', string=lambda t: t and "Generation" in t).get_text().split()[1]
            #print(generation)
            pokemonData.append(generation)
        
        elif elem == 'Hp':                                                                                          # Get the base HP stat of that Pokémon
            hp = soup.find_all('a', title=lambda t: t and "HP" in t)                                                # Filter all the anchor that contains (HP) in the title
            index = selectCorrectStats(newname, form, hp)
            pokemonData.append((int) (hp[index].parent.find_next_sibling('div').text))

        elif elem == 'Attack':                                                                                      # Get the base Attack stat of that Pokémon
            attack = soup.find_all('a', href=lambda t: t and "Stat#Attack" in t)                                    # Filter all the anchor that contains (Attack) in the title
            index = selectCorrectStats(newname, form, attack)
            pokemonData.append((int) (attack[index].parent.find_next_sibling('div').text))

        elif elem == 'Defense':                                                                                     # Get the base Defense stat of that Pokémon
            defense = soup.find_all('a', href=lambda t: t and "Stat#Defense" in t)                                  # Filter all the anchor that contains (Defense) in the title
            index = selectCorrectStats(newname, form, defense)
            pokemonData.append((int) (defense[index].parent.find_next_sibling('div').text))

        elif elem == 'SpecialAttack':                                                                               # Get the base Special Attack stat of that Pokémon
            specialattack = soup.find_all('a', href=lambda t: t and "Stat#Special_Attack" in t)                     # Filter all the anchor that contains (Special_Attack) in the title
            index = selectCorrectStats(newname, form, specialattack)
            pokemonData.append((int) (specialattack[index].parent.find_next_sibling('div').text))

        elif elem == 'SpecialDefense':                                                                              # Get the base Special Defense stat of that Pokémon
            specialdefense = soup.find_all('a', href=lambda t: t and "Stat#Special_Defense" in t)                   # Filter all the anchor that contains (Special_Defense) in the title
            index = selectCorrectStats(newname, form, specialdefense)
            pokemonData.append((int) (specialdefense[index].parent.find_next_sibling('div').text))

        elif elem == 'Speed':                                                                                       # Get the base Speed stat of that Pokémon
            speed = soup.find_all('a', href=lambda t: t and "Stat#Speed" in t)                                      # Filter all the anchor that contains (Speed) in the title
            index = selectCorrectStats(newname, form, speed)
            pokemonData.append((int) (speed[index].parent.find_next_sibling('div').text))

        elif elem == 'TotalStats':                                                                                  # Get the total stats (sum of the previous ones) of that Pokémon
            totalstats = soup.find_all('div', string=lambda t: t and "Total:" in t)[-1]                             # Filter all the anchor that contains (Ability) in the title
            pokemonData.append((int) (totalstats.find_next_sibling().text))

        elif elem == 'Weight':                                                                                      # Get the weight of the current Pokémon
            weight = soup.find('a', title=lambda t: t and "Weight" in t)
            pokemonData.append((float) (weight.parent.find_next_sibling().findChild().findChild().findChildren()[1].text[:-3]))

        elif elem == 'Height':                                                                                      # Get the weight of the current Pokémon
            height = soup.find('a', text=lambda t: t and "Height" in t)
            pokemonData.append((float) (height.parent.find_next_sibling().findChild().findChild().findChildren()[1].text[:-3]))

        elif elem == 'GenderProbM':
            prob = 0.0
            maleProb = soup.find('span', string=lambda t: t and "% male" in t)
            femaleProb = soup.find('span', string=lambda t: t and "% female" in t)
            if maleProb is None:                                                                                    # If we do not have information of the male gender
                if femaleProb is None:                                                                              # If we do not have information about the female gender => it has unknown gender
                    prob = '-'
                else:                                                                                               # If we do have information about the female ratio, it can only be female.
                    prob = 0.0
            else:                                                                                                   # If not, we can directly take it.
                maleProb = (float) (maleProb.get_text()[:-6])
                prob = maleProb/100.0                        
            pokemonData.append(prob)
        
        elif elem == 'CatchRate':
            rate = soup.find('a', title=lambda t: t and "Catch rate" in t).find_next('td').get_text().split()[0]
            pokemonData.append(rate)
        
        elif elem == 'EggCycles':
            cycles = soup.find('a', title=lambda t: t and "Egg cycle" in t).find_next('td').get_text().split()[0]
            pokemonData.append(cycles)

        elif elem == 'EggGroup':
            groups = []
            search = soup.find_all('a', title=lambda t: t and "(Egg Group)" in t)
            for e in search:
                if not e.get_text().split()[-1] in ["Group", "Groups"] and not e.get_text() == "No Eggs Discovered":
                    groups.append(e.get_text())
            if len(groups) == 0:
                groups = '-'
            else:
                groups = pd.unique(groups)
            pokemonData.append(groups)
        
        elif elem == 'LevelingRate':
            rate = soup.find('span', string=lambda t: t and "Leveling rate" in t).find_next('td').get_text()
            pokemonData.append(rate)

        elif elem == 'BaseFriendship':
            friendship = soup.find('span', string=lambda t: t and "Base friendship" in t).find_next('td').get_text()
            pokemonData.append(friendship)

        elif elem == 'IsLegendary':
            islegendary = 0
            if "Legendary Pokémon" in soup.find('script').get_text():
                islegendary = 1
            pokemonData.append(islegendary)
        
        elif elem == 'IsMythical':
            ismythical = 0
            if "Mythical Pokémon" in soup.find('script').get_text():
                ismythical = 1
            pokemonData.append(ismythical)
        
        elif elem == 'IsUltraBeast':
            isub = 0
            if "Ultra Beast" in soup.find('script').get_text():
                isub = 1
            pokemonData.append(isub)
        
        elif elem == 'HasMega':
            hasmega = 0
            if "Pokémon with Mega Evolutions" in soup.find('script').get_text():
                hasmega = 1
            pokemonData.append(hasmega)
        
        elif elem == 'EvoStage':

            ret = None
            posregional = form.split()[0]
            fullform = None
            realname = soup.find('title').get_text()[:-66]
            if posregional in REGIONAL_VARIATIONS:
                fullform = ' '.join(name.split()[1:]) + ' ' + posregional + ' Form'
            else:
                fullform = name
            found = False
            possible_stages = ["Unevolved", "First Evolution", "Second Evolution"]
            stage = None
            real_j = None
            k = 0
            # We first search if that Pokémon and form have a specific evolution chain
            while k < len(possible_stages) and not found:
                ts = soup.find_all('small', string=lambda t: t and possible_stages[k] in t)
                j = 0
                while not found and j < len(ts):
                    t = ts[j].find_parent('table').find_parent('table')
                    if not t is None:
                        x = t.find('small', string=lambda t: t and possible_stages[k] in t).find_next('span')
                        if not x is None:
                            x = x.get_text()
                            curform = t.find('small', string=lambda t: t and possible_stages[k] in t).find_next('span').find_next('small').get_text()
                            #print('x: ',x, ', curform: ', curform, ', fullform: ', fullform, ', realname: ', realname)
                            if x + ' ' + curform == fullform:
                                found = True
                                stage = possible_stages[k]
                                real_j = j
                    j = j+1
                k = k+1

            # In case there is, we choose it
            if found:
                if stage == "Unevolved":
                    ret = 1
                elif stage == "First Evolution":
                    ret = 2
                else:
                    ret = 3
            # If not, we choose the first evolution chain found
            else:
                if soup.find('small', string=lambda t: t and "Unevolved" in t) is None:                                     # Phione's case, does not have an evolution chain at all
                    ret = 1
                else:
                    t = soup.find('small', string=lambda t: t and "Unevolved" in t).find_parent('table').find_parent('table')
                    if t is None:
                        t = soup.find('small', string=lambda t: t and "Unevolved" in t).find_parent('table')
                    unevolved = t.find('small', string=lambda t: t and "Unevolved" in t).find_next('span').get_text()
                    if unevolved == realname:
                        ret = 1
                    else:
                        if not t.find('small', string=lambda t: t and "First Evolution" in t) is None:
                            firstevo = t.find('small', string=lambda t: t and "First Evolution" in t).find_next('span').get_text()
                            if firstevo == realname:
                                ret = 2
                            else:
                                ret = 3
                        else:
                            ret = 1
            pokemonData.append(ret)

        elif elem == 'TotalEvoStages':
            ret = None
            posregional = form.split()[0]
            fullform = None
            realname = soup.find('title').get_text()[:-66]
            if posregional in REGIONAL_VARIATIONS:
                fullform = ' '.join(name.split()[1:]) + ' ' + posregional + ' Form'
            else:
                fullform = name
            found = False
            possible_stages = ["Unevolved", "First Evolution", "Second Evolution"]
            stage = None
            real_j = None
            k = 0
            # We first search if that Pokémon and form have a specific evolution chain, if it has, we choose it
            while k < len(possible_stages) and not found:
                ts = soup.find_all('small', string=lambda t: t and possible_stages[k] in t)
                j = 0
                while not found and j < len(ts):
                    t = ts[j].find_parent('table').find_parent('table')
                    if not t is None:
                        x = t.find('small', string=lambda t: t and possible_stages[k] in t).find_next('span')
                        if not x is None:
                            x = x.get_text()
                            curform = t.find('small', string=lambda t: t and possible_stages[k] in t).find_next('span').find_next('small').get_text()
                            #print('x: ',x, ', curform: ', curform, ', fullform: ', fullform, ', realname: ', realname)
                            if x + ' ' + curform == fullform:
                                found = True
                                stage = possible_stages[k]
                                real_j = j
                    j = j+1
                k = k+1

            # In case it was not found, we select the first one
            if not found:                                                                                       # We select the first appearance
                real_j = 0

            #print("Found, with ", stage, 'and', real_j)
            if stage == "Second Evolution":                                                                     # We already know it
                ret = 3
            else:
                if soup.find('small', string=lambda t: t and "Unevolved" in t) is None:                         # Phione's case, does not have an evolution chain at all
                    ret = 1
                else:
                    t = soup.find_all('small', string=lambda t: t and "Unevolved" in t)[real_j].find_parent('table').find_parent('table')   # We select the table
                    if t is None:
                        t = soup.find_all('small', string=lambda t: t and "Unevolved" in t)[real_j].find_parent('table')
                    if not t.find('small', string=lambda t: t and "Second Evolution" in t) is None:             # If it has a second evolution stage:
                        ret = 3
                    elif not t.find('small', string=lambda t: t and "First Evolution" in t) is None:            # If it has a first evolution stage:
                        ret = 2
                    else:                                                                                       # In any other case
                        ret = 1
            pokemonData.append(ret)

        elif elem == 'PreevoName':
            ret = None

            if name == 'Galarian Darmanitan Zen Mode':
                ret = 'Galarian Darumaka'
            else:
                posregional = form.split()[0]
                fullform = None
                realname = soup.find('title').get_text()[:-66]
                if posregional in REGIONAL_VARIATIONS:
                    fullform = ' '.join(name.split()[1:]) + ' ' + posregional + ' Form'
                else:
                    fullform = name
                found = False
                possible_stages = ["Unevolved", "First Evolution", "Second Evolution"]
                stage = None
                real_j = None
                k = 0
                # We first search if that Pokémon and form have a specific evolution chain, if it has, we choose it
                while k < len(possible_stages) and not found:
                    ts = soup.find_all('small', string=lambda t: t and possible_stages[k] in t)
                    j = 0
                    while not found and j < len(ts):
                        t = ts[j].find_parent('table').find_parent('table')
                        if not t is None:
                            x = t.find('small', string=lambda t: t and possible_stages[k] in t).find_next('span')
                            if not x is None:
                                x = x.get_text()
                                curform = t.find('small', string=lambda t: t and possible_stages[k] in t).find_next('span').find_next('small').get_text()
                                #print('x: ',x, ', curform: ', curform, ', fullform: ', fullform, ', realname: ', realname)
                                if x + ' ' + curform == fullform:
                                    found = True
                                    stage = possible_stages[k]
                                    real_j = j
                        j = j+1
                    k = k+1

                # In case it was not found, we select the first one
                # In case there is, we choose it
                if found:
                    search_unevolved = soup.find_all('small', string=lambda t: t and "Unevolved" in t)[real_j]
                else:
                    search_unevolved = soup.find('small', string=lambda t: t and "Unevolved" in t)
                
                if search_unevolved is None:                                                                    # Phione's case, does not have an evolution chain at all
                    ret = "No Preevolution"
                else:
                    t = search_unevolved.find_parent('table').find_parent('table')
                    if t is None:
                        t = search_unevolved.find_parent('table')
                    unevolved = t.find('small', string=lambda t: t and "Unevolved" in t).find_next('span').get_text()
                    if unevolved == realname:
                        ret = "No Preevolution"
                    else:
                        if not t.find('small', string=lambda t: t and "First Evolution" in t) is None:
                            firstevo = t.find('small', string=lambda t: t and "First Evolution" in t).find_next('span')
                            #print(firstevo)
                            if firstevo.get_text() == realname:
                                realname = t.find('small', string=lambda t: t and "Unevolved" in t).find_next('span').get_text()
                                possible_variation = t.find('small', string=lambda t: t and "Unevolved" in t).find_next('span').find_next('small').get_text()
                            else:
                                realname = t.find('small', string=lambda t: t and "First Evolution" in t).find_next('span').get_text()
                                possible_variation = t.find('small', string=lambda t: t and "First Evolution" in t).find_next('span').find_next('small').get_text()

                            if possible_variation is None:
                                ret = realname
                            else:
                                if possible_variation.split()[0] in REGIONAL_VARIATIONS:
                                    new_name = possible_variation.split()[0] + ' ' + realname
                                else:
                                    new_name = realname + ' ' + possible_variation
                                
                                if new_name in scrapped:
                                    ret = new_name
                                else:
                                    ret = realname
                        else:
                            ret = "No Preevolution"
                #print(ret)
            pokemonData.append(ret)
            #print("Final Extracted Data:", pokemonData)

    scrapped.append(pokemonData)

    return scrapped

def allPokemonStats():
    """Get the stats of every Pokémon by going through every URL and getting the info. This function processes each Pokémon by fetching data from its URL and handles errors."""
    
    # Get all the Pokémon URLs
    pokemonUrls = extractURLs()

    # Extract Pokemon names (keys) into a list
    listkeys = list(pokemonUrls.keys())

    # Print each Pokémon name in the list (for verification)
    for i in range(len(listkeys)):
        print(listkeys[i])

    #  Process each Pokémon in the list with a progress bar (using tqdm)
    for i in tqdm(range(len(listkeys))):
        # Fix the specific name error for 'Oricorio Pa’u Style'
        if listkeys[i] == 'Oricorio Pa’u Style':
            # Correct the name in the dictionary to avoid errors
            pokemonUrls['Oricorio Pa\'u Style'] = pokemonUrls.pop(listkeys[i])
            listkeys[i] = 'Oricorio Pa\'u Style'                                                            # Update the key in the list as well

        # Fetch Pokémon data using the name and corresponding URL, and append to all_pkmn_data
        pokemon_data = getPokemonData(listkeys[i], pokemonUrls[listkeys[i]])
    scrapped.append(pokemon_data)


def WriteListToCSV(csv_file, csv_columns, data_list):
    with open(csv_file, 'w', newline='') as csvfile:
        writer = csv.writer(csvfile, dialect='excel', quoting=csv.QUOTE_NONNUMERIC)
        
        #print(f"DEBUG: Writing to CSV -> {data_list}")                                                     
        #print(f"Scraped list -> {scrapped}")
        
        writer.writerow(csv_columns)                                                                        # Write headers
        for data in data_list:
            if isinstance(data, str):                                                                       # Prevent splitting strings into characters
                data = [data]  
            writer.writerow(data)                                                                           # Write Pokémon data

# Testing
testing = False

if testing:
    getPokemonData('Floette Blue Flower', '/wiki/Floette_(Pokémon)')
    getPokemonData('Floette Yellow Flower', '/wiki/Floette_(Pokémon)')
    getPokemonData('Floette Orange Flower', '/wiki/Floette_(Pokémon)')
    getPokemonData('Floette White Flower', '/wiki/Floette_(Pokémon)')
    getPokemonData('Floette', '/wiki/Floette_(Pokémon)')
    """
    getPokemonData('Hoopa Confined', '/wiki/Hoopa_(Pokémon)')
    getPokemonData('Hoopa Unbound', '/wiki/Hoopa_(Pokémon)')
    getPokemonData('Meowth', '/wiki/Meowth_(Pokémon)')
    getPokemonData('Alolan Meowth', '/wiki/Meowth_(Pokémon)')
    getPokemonData('Galarian Meowth', '/wiki/Meowth_(Pokémon)')
    getPokemonData('Ogerpon Teal Mask', '/wiki/Ogerpon_(Pokémon)')
    getPokemonData('Ogerpon Wellspring Mask', '/wiki/Ogerpon_(Pokémon)')
    getPokemonData('Ogerpon Hearthflame Mask', '/wiki/Ogerpon_(Pokémon)')
    getPokemonData('Ogerpon Cornerstone Mask', '/wiki/Ogerpon_(Pokémon)')
    getPokemonData('Azelf', '/wiki/Azelf_(Pokemon)')
    getPokemonData('Rotom', '/wiki/Rotom_(Pokémon)')
    getPokemonData('Heat Rotom', '/wiki/Rotom_(Pokémon)')
    getPokemonData('Mow Rotom', '/wiki/Rotom_(Pokémon)')
    getPokemonData('Wash Rotom', '/wiki/Rotom_(Pokémon)')
    getPokemonData('Frost Rotom', '/wiki/Rotom_(Pokémon)')
    getPokemonData('Fan Rotom', '/wiki/Rotom_(Pokémon)')
    getPokemonData('Darmanitan Standard Mode', '/wiki/Darmanitan_(Pokémon)')
    getPokemonData('Darmanitan Zen Mode', '/wiki/Darmanitan_(Pokémon)')
    getPokemonData('Darmanitan Galarian Form', '/wiki/Darmanitan_(Pokémon)')
    getPokemonData('Darmanitan Zen Mode(Galarian Form)', '/wiki/Darmanitan_(Pokémon)')
    getPokemonData('Basculin Red-Striped Form', '/wiki/Basculin_(Pokémon)')
    getPokemonData('Basculin Blue-Striped Form', '/wiki/Basculin_(Pokémon)')
    getPokemonData('Basculin White-Striped Form', '/wiki/Basculin_(Pokémon)')
    getPokemonData('Ursaluna', '/wiki/Ursaluna_(Pokémon)')
    getPokemonData('Bloodmoon Ursaluna', '/wiki/Ursaluna_(Pokémon)')
    getPokemonData('Calyrex', '/wiki/Calyrex_(Pokémon)')
    getPokemonData('Ice Rider Calyrex', '/wiki/Calyrex_(Pokémon)')
    getPokemonData('Shadow Rider Calyrex', '/wiki/Calyrex_(Pokémon)')
    getPokemonData('Lycanroc Midday Form', '/wiki/Lycanroc_(Pokémon)')
    getPokemonData('Lycanroc Midnight Form', '/wiki/Lycanroc_(Pokémon)')
    getPokemonData('Lycanroc Dusk Form', '/wiki/Lycanroc_(Pokémon)')
    getPokemonData('Indeedee Male', '/wiki/Indeedee_(Pokémon)')
    getPokemonData('Indeedee Female', '/wiki/Indeedee_(Pokémon)')
    getPokemonData('Necrozma', '/wiki/Necrozma_(Pokémon)')
    getPokemonData('Necrozma Dusk Mane', '/wiki/Necrozma_(Pokémon)')
    getPokemonData('Necrozma Dawn Wings', '/wiki/Necrozma_(Pokémon)')
    getPokemonData('Ursaluna', '/wiki/Ursaluna_(Pokémon)')
    getPokemonData('Bloodmoon Ursaluna', '/wiki/Ursaluna_(Pokémon)')
    getPokemonData('Calyrex', '/wiki/Calyrex_(Pokémon)')
    getPokemonData('Ice Rider Calyrex', '/wiki/Calyrex_(Pokémon)')
    getPokemonData('Koffing', '/wiki/Koffing_(Pokémon)')
    getPokemonData('Victini', '/wiki/Victini_(Pokémon)')
    getPokemonData('Raichu', '/wiki/Raichu_(Pokémon)')
    getPokemonData('Alolan Raichu', '/wiki/Raichu_(Pokémon)')
    getPokemonData('Oricorio Pa\'u Style', '/wiki/Oricorio_(Pokémon)')
    getPokemonData('Groudon', '/wiki/Groudon_(Pokémon)')
    getPokemonData('Heat Rotom', '/wiki/Rotom_(Pokémon)')
    getPokemonData('Galarian Darmanitan', '/wiki/Darmanitan_(Pokémon)')
    getPokemonData('Black Kyurem', '/wiki/Kyurem_(Pokémon)')
    getPokemonData('Darmanitan Zen Mode(Galarian Form)', '/wiki/Darmanitan_(Pokémon)')
    getPokemonData('Necrozma', '/wiki/Necrozma_(Pokémon)')
    getPokemonData('Necrozma Dusk Mane', '/wiki/Necrozma_(Pokémon)')
    getPokemonData('Necrozma Dawn Wings', '/wiki/Necrozma_(Pokémon)')
    getPokemonData('Zacian Hero of Many Battles', '/wiki/Zacian_(Pokémon)')
    getPokemonData('Galarian Linoone', '/wiki/Linoone_(Pokémon)')
    getPokemonData('Obstagoon', '/wiki/Obstagoon_(Pokémon)')
    getPokemonData('Basculegion', '/wiki/Basculegion_(Pokémon)')
    getPokemonData('Eevee', '/wiki/Eevee_(Pokémon)')
    getPokemonData('Phione', '/wiki/Phione_(Pokémon)')
    getPokemonData('Nihilego', '/wiki/Nihilego_(Pokémon)')
    getPokemonData('Galarian Linoone', '/wiki/Linoone_(Pokémon)')
    getPokemonData('Nihilego', '/wiki/Nihilego_(Pokémon)')
    getPokemonData('Mew', '/wiki/Mew_(Pokémon)')
    getPokemonData('Vespiquen', '/wiki/Vespiquen_(Pokémon)')
    getPokemonData('Snorlax', '/wiki/Snorlax_(Pokémon)')
    getPokemonData('Ampharos', '/wiki/Ampharos_(Pokémon)')
    getPokemonData('Tyrogue', '/wiki/Tyrogue_(Pokémon)')
    getPokemonData('Exeggutor', '/wiki/Exeggutor_(Pokémon)')
    getPokemonData('Alolan Exeggutor', '/wiki/Exeggutor_(Pokémon)')
    getPokemonData('Dragonite', '/wiki/Dragonite_(Pokémon)')
    getPokemonData('Shiftry', '/wiki/Shiftry_(Pokémon)')
    getPokemonData('Deoxys Attack Forme', '/wiki/Deoxys_(Pokémon)')
    getPokemonData('Cresselia', '/wiki/Cresselia_(Pokémon)')
    getPokemonData('Alolan Sandshrew', '/wiki/Sandshrew_(Pokémon)')
    getPokemonData('Rattata', '/wiki/Rattata_(Pokémon)')
    getPokemonData('Charizard', '/wiki/Charizard_(Pokémon)')
    getPokemonData('Zacian Hero of Many Battles', '/wiki/Zacian_(Pokémon)')"""
else:
    allPokemonStats()
    # Get the path of the current Python file's directory
current_folder = os.path.dirname(os.path.abspath(__file__))

# Create the full path for the CSV file within the same folder
csv_file_path = os.path.join(current_folder, "data", "Pokemon.csv")

# Call the function with the updated file path
WriteListToCSV(csv_file_path, INFO, scrapped)