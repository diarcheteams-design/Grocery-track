// Common Indian brands for product recognition
const COMMON_INDIAN_BRANDS = [
  'Amul', 'Nandini', 'Mother Dairy', 'Heritage', 'Arokya',
  'Britannia', 'Parle', 'Nestle', 'Cadbury', 'ITC', 'Tata',
  'Haldiram', 'MTR', 'Dabur', 'Patanjali', 'Kwality', 'Govardhan',
  'Milky Mist', 'Aavin', 'Bingo', 'Sunfeast', 'Paras', 'Vadilal',
  'Himalaya', 'Colgate', 'Pepsodent', 'Closeup', 'Lux', 'Lifebuoy',
  'Dettol', 'Santoor', 'Pond\'s', 'Fairlovely', 'Vaseline',
  'Cinthol', 'Medimix', 'MysoreSandal', 'Annapurna', 'Fortune',
  'Dhara', 'Fabelle', 'TataSalt', 'TataTea', 'TajMahalTea',
  'RedLabel', 'Bru', 'Nescafe', 'Kissan', 'Ruchil', 'Gowardhan',
  'Verka', 'Prakash', 'Go', 'Real', 'Maaza', 'Slice', 'Fanta',
  'CocaCola', 'Pepsi', 'ThumsUp', 'Sprite', 'Mirinda', '7UP',
  'MountainDew', 'Lays', 'Kurkure', 'Bags', 'TooYumm', 'Oreo',
  'HideNSeek', 'JimJam', 'GoodDay', 'Marie', 'Monaco', 'Tiger',
  'ParleG', 'Kracks', 'Cheetos', 'Doritos', 'UncleChips', 'Bingo!',
  'Cloud9', 'Tang', 'Complan', 'Horlicks', 'Boost', 'Bournvita',
  'Protinex', 'Nespray', 'Milo', 'Activia', 'Vita', 'Fruitella',
  'Mint-o-fresh', 'Poppins', 'Mentos', 'Stride', 'Emami', 'VLCC',
  'Vaadi Herbals', 'Khadi Natural', 'Himalaya Herbals', 'ForestEssentials',
  'Kama Ayurveda', 'Sesa', 'OrganicIndia', 'Patanjali', 'Divya'
];

// Convert to lowercase for case-insensitive matching
const COMMON_INDIAN_BRANDS_LOWER = COMMON_INDIAN_BRANDS.map(brand => brand.toLowerCase());

module.exports = {
  COMMON_INDIAN_BRANDS,
  COMMON_INDIAN_BRANDS_LOWER
};