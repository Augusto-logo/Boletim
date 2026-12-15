const BRAZILIAN_DDDS = new Set([
  '11',
  '12',
  '13',
  '14',
  '15',
  '16',
  '17',
  '18',
  '19',
  '21',
  '22',
  '24',
  '27',
  '28',
  '31',
  '32',
  '33',
  '34',
  '35',
  '37',
  '38',
  '41',
  '42',
  '43',
  '44',
  '45',
  '46',
  '47',
  '48',
  '49',
  '51',
  '53',
  '54',
  '55',
  '61',
  '62',
  '63',
  '64',
  '65',
  '66',
  '67',
  '68',
  '69',
  '71',
  '73',
  '74',
  '75',
  '77',
  '79',
  '81',
  '82',
  '83',
  '84',
  '85',
  '86',
  '87',
  '88',
  '89',
  '91',
  '92',
  '93',
  '94',
  '95',
  '96',
  '97',
  '98',
  '99',
])

export function normalizeDdd(value: string): string {
  return value.replace(/\D/g, '').slice(0, 2)
}

export function normalizeLocalPhone(value: string): string {
  return value.replace(/\D/g, '').slice(0, 9)
}

export function validResponsiblePhone(
  ddd: string,
  localPhone: string,
): boolean {
  return BRAZILIAN_DDDS.has(ddd) && validLocalPhone(localPhone)
}

export function phoneValidationMessage(
  ddd: string,
  localPhone: string,
): string {
  if (!ddd && !localPhone) return ''
  if (ddd && ddd.length < 2) return ''
  if (ddd && !BRAZILIAN_DDDS.has(ddd)) {
    return 'Informe um DDD brasileiro válido.'
  }
  if (localPhone.length === 8 && !/^[2-5]\d{7}$/.test(localPhone)) {
    return 'Telefone fixo deve ter 8 dígitos e começar por 2, 3, 4 ou 5.'
  }
  if (localPhone.length === 9 && !/^9\d{8}$/.test(localPhone)) {
    return 'Celular deve ter 9 dígitos e começar por 9.'
  }
  return ''
}

function validLocalPhone(localPhone: string): boolean {
  return /^[2-5]\d{7}$/.test(localPhone) || /^9\d{8}$/.test(localPhone)
}

export function responsiblePhone(ddd: string, localPhone: string): string {
  return `55${ddd}${localPhone}`
}
