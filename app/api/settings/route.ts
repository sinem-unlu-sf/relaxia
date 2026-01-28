import { NextResponse } from 'next/server'

export async function POST(request: Request) {
  try {
    const settings = await request.json()
    return NextResponse.json({ ok: true, settings })
  } catch (error) {
    return NextResponse.json(
      { ok: false, error: (error as Error).message || 'Invalid JSON' },
      { status: 400 }
    )
  }
}
