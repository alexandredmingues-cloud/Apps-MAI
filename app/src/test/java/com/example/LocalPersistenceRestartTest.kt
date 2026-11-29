package com.example

import android.content.Context
import androidx.room.Room
import androidx.test.core.app.ApplicationProvider
import com.example.data.local.AcquereurEntity
import com.example.data.local.AcquereurRepository
import com.example.data.local.MontyLocalDatabase
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.test.runTest
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config

/**
 * Reprise après redémarrage : la base Room locale doit conserver les acquéreurs
 * entre deux ouvertures de l'application, et le seed initial ne doit pas dupliquer
 * les contacts déjà présents.
 */
@RunWith(RobolectricTestRunner::class)
@Config(sdk = [36])
class LocalPersistenceRestartTest {

    private lateinit var context: Context
    private var db: MontyLocalDatabase? = null

    @Before
    fun setup() {
        context = ApplicationProvider.getApplicationContext()
        context.deleteDatabase(DB_NAME)
    }

    @After
    fun tearDown() {
        db?.close()
        context.deleteDatabase(DB_NAME)
    }

    private fun openDatabase(): MontyLocalDatabase =
        Room.databaseBuilder(context, MontyLocalDatabase::class.java, DB_NAME)
            .allowMainThreadQueries()
            .build()
            .also { db = it }

    @Test
    fun `acquereurs and statuses survive a full app restart`() = runTest {
        val firstRun = openDatabase()
        val repository = AcquereurRepository(firstRun.acquereurDao())
        val insertedId = repository.insert(
            AcquereurEntity(
                fullName = "Redémarrage — Léa",
                phone = "06 77 88 99 00",
                email = "lea.restart@monty.fr",
                status = "Nouveau prospect",
                budgetMax = 420000L,
                downPayment = 60000L,
                propertyType = "Appartement",
                sectorsSummary = "Port Marianne (34000)",
                minSurface = 70L,
                minRooms = 3L,
                essentialCriteria = "Balcon",
                timelineDelai = "Sous 6 mois",
                bankApproval = "En cours"
            )
        )
        repository.updateStatus(insertedId, "Offre en cours")
        firstRun.close()

        val secondRun = openDatabase()
        val reloaded = AcquereurRepository(secondRun.acquereurDao()).allAcquereurs.first()
        val persisted = reloaded.single { it.id == insertedId }
        assertEquals("Offre en cours", persisted.status)
        assertEquals(420000L, persisted.budgetMax)
        assertEquals(1, reloaded.size)
    }

    @Test
    fun `seedIfEmpty stays idempotent across restarts and never duplicates contacts`() = runTest {
        val firstRun = openDatabase()
        AcquereurRepository(firstRun.acquereurDao()).seedIfEmpty()
        val seededCount = AcquereurRepository(firstRun.acquereurDao()).allAcquereurs.first().size
        firstRun.close()

        val secondRun = openDatabase()
        val repository = AcquereurRepository(secondRun.acquereurDao())
        repository.seedIfEmpty()
        val contacts = repository.allAcquereurs.first()

        assertEquals(seededCount, contacts.size)
        assertTrue(contacts.size > 0)
        assertEquals(contacts.size, contacts.map { it.email }.toSet().size)
    }

    private companion object {
        const val DB_NAME = "monty-immo-restart-test.db"
    }
}
