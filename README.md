# Concours de danse avec le robot Marty

Marty suit un parcours de dalles colorées. Un fichier de chorégraphie définit ses déplacements et les gestes à exécuter selon la couleur détectée. Une seconde application enregistre les robots participants et calcule leur score.

## Lancer un concours de danse

Pour reproduire le projet, il faut un ordinateur avec Python 3 et un robot Marty équipé d’un capteur de couleur, accessible en Wi-Fi.

1. Depuis la racine du dépôt, installer les dépendances et lancer l’application de notation.

   ```sh
   python -m pip install -r approbot/requirements.txt
   python -m appserver
   ```

2. Dans l’application de notation, cliquer sur **Démarrer**, puis copier l’adresse du serveur. Le bouton **Charger** permet d’importer un fichier de règles `.battle`.
3. Ouvrir un second terminal à la racine du dépôt, puis lancer l’application de pilotage.

   ```sh
   cd approbot
   python main.py
   ```

4. Saisir l’adresse IP de Marty et cliquer sur **Connect**. Coller ensuite l’adresse du serveur de notation, vérifier la connexion avec **Check server**, puis cliquer sur **Register robot**.
5. Placer le capteur au-dessus d’une dalle et cliquer sur **Read color** pour vérifier la couleur détectée. Cliquer sur **Load .dance**, sélectionner [la chorégraphie d’exemple](approbot/example.dance), puis cliquer sur **Start choreography**.

L’application de pilotage cherche [le fichier d’étalonnage](approbot/color_calibration.json) dans le répertoire courant. Il faut donc la lancer depuis `approbot/`. Pour adapter la détection aux dalles et à l’éclairage de la pièce, exécuter `python color_calibration.py` depuis ce même répertoire et suivre les indications.

## Comprendre une chorégraphie

Dans un fichier `.dance`, la section `SEQ` décrit le parcours. La section `ACT` associe chaque couleur à une série de gestes. Dans l’exemple fourni, la ligne `G ALU ARU XHP` indique que, sur une dalle verte (`G`), Marty lève le bras gauche (`ALU`), lève le bras droit (`ARU`) et affiche une expression joyeuse (`XHP`).

Le fichier `.battle` définit le barème. Les règles sont regroupées par couleur. Par exemple, dans la section `[R]` (rouge), la règle `ALB+ARB = 1` accorde un point si Marty effectue les deux mouvements de bras indiqués.

## Piloter Marty manuellement

Depuis **la racine du dépôt**, exécuter `python main.py` pour ouvrir l’interface de commande manuelle. Après avoir saisi l’adresse IP du robot et cliqué sur **Connect**, on peut le faire marcher, danser, saluer ou donner un coup de pied. L’interface permet aussi d’arrêter le robot, de consulter le niveau de batterie et de lire les mesures de l’accéléromètre.
