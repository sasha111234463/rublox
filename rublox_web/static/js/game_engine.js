document.addEventListener('DOMContentLoaded', function() {
    const gameArea = document.getElementById('gameArea');
    const player = document.createElement('div');

    // Создаём игрока
    player.style.position = 'absolute';
    player.style.width = '30px';
    player.style.height = '30px';
    player.style.backgroundColor = 'blue';
    player.style.left = '50px';
    player.style.top = '50px';
    gameArea.appendChild(player);

    let playerX = 50;
    let playerY = 50;

    // Обработчик клавиш
    document.addEventListener('keydown', function(e) {
        switch(e.key) {
            case 'ArrowLeft':
                playerX -= 10;
                break;
            case 'ArrowRight':
                playerX += 10;
                break;
            case 'ArrowUp':
                playerY -= 10;
                break;
            case 'ArrowDown':
                playerY += 10;
                break;
        }

        // Ограничиваем движение в пределах игрового поля
        const maxX = gameArea.offsetWidth - player.offsetWidth;
        const maxY = gameArea.offsetHeight - player.offsetHeight;

        playerX = Math.max(0, Math.min(playerX, maxX));
        playerY = Math.max(0, Math.min(playerY, maxY));

        player.style.left = playerX + 'px';
        player.style.top = playerY + 'px';

        // Проверяем столкновения с блоками
        checkCollisions();
    });

    // Добавляем блоки из данных игры
    addGameBlocks();

    function addGameBlocks() {
        // Получаем данные игры из контекста (передается через шаблон)
        const gameData = window.gameData || {};
        const blocks = gameData.map_data || [];

        blocks.forEach(blockData => {
            const block = document.createElement('div');
            block.style.position = 'absolute';
            block.style.width = blockData.width + 'px';
            block.style.height = blockData.height + 'px';
            block.style.backgroundColor = blockData.color;
            block.style.left = blockData.x + 'px';
            block.style.top = blockData.y + 'px';
            gameArea.appendChild(block);
        });
    }

    function checkCollisions() {
        const playerRect = player.getBoundingClientRect();
        const blocks = gameArea.querySelectorAll('div:not([style*="blue"])'); // все блоки кроме игрока

        for (const block of blocks) {
            const blockRect = block.getBoundingClientRect();
            if (
                playerRect.left < blockRect.right &&
                playerRect.right > blockRect.left &&
                playerRect.top < blockRect.bottom &&
                playerRect.bottom > blockRect.top
            ) {
                // Столкновение обнаружено
                console.log('Столкновение с блоком!');
                // Здесь можно добавить логику: проигрыш, сбор предмета и т.д.
            }
        }
    }
});
